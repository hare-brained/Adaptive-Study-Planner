from werkzeug.security import generate_password_hash
from algorithms.timetable_generator import generate_weekly_timetable
from auth import admin_required, student_required, login_required
from algorithms.engagement_analyzer import analyze_engagement
from flask import Flask, render_template, request, redirect, url_for, send_file, abort, flash
from email.message import EmailMessage
import hashlib
import math
import os
import secrets
import smtplib
import sqlite3
import ssl
import time
from urllib.parse import urljoin, urlsplit

from flask import session
from werkzeug.security import check_password_hash
import uuid
from flask import request, jsonify
from werkzeug.utils import secure_filename
import pandas as pd
import joblib
from datetime import date, timedelta
from database.db import get_connection
from database.gate_curriculum import initialize_gate_curriculum
from database.quiz_question_bank import seed_quiz_questions_for_topic
from datetime import datetime
from ml_engine.feature_extraction import extract_features
from algorithms.prioritization import calculate_priority, get_priority_level
from algorithms.timetable_generator import (
    reschedule_session,
    detect_missed_sessions,
    auto_reschedule_missed_sessions
)

model = joblib.load(
    "ml_engine/logistic_regression_model.pkl"
)

from algorithms.prioritization import (
    calculate_priority,
    get_priority_level
)

app = Flask(__name__)
app.secret_key = "adaptive-study-planner-dev-key"


def can_access_student(student_id):
    return (
        session.get("role") == "admin"
        or (
            session.get("role") == "student"
            and session.get("student_id") == student_id
        )
    )


# =====================================
# LEARNING MATERIAL UPLOAD CONFIGURATION
# =====================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "uploads",
    "learning_materials"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Maximum upload size: 20 MB
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "pdf",
    "ppt",
    "pptx",
    "doc",
    "docx",
    "txt"
}
# Load trained ML model
model = joblib.load(
    "ml_engine/logistic_regression_model.pkl"
)

FEATURES = [
    "average_previous_score",
    "latest_score",
    "score_trend",
    "attempt_count",
    "quiz_accuracy",
    "average_response_time",
    "study_completion_rate",
    "topic_difficulty",
    "days_to_exam"
]

# Sample topics for the dashboard
topics = [
    {
        "name": "Memory Management",
        "average_previous_score": 45,
        "latest_score": 40,
        "score_trend": -5,
        "attempt_count": 3,
        "quiz_accuracy": 0.45,
        "average_response_time": 55,
        "study_completion_rate": 0.35,
        "topic_difficulty": 5,
        "days_to_exam": 3
    },
    {
        "name": "Routing",
        "average_previous_score": 75,
        "latest_score": 70,
        "score_trend": -5,
        "attempt_count": 4,
        "quiz_accuracy": 0.75,
        "average_response_time": 30,
        "study_completion_rate": 0.80,
        "topic_difficulty": 3,
        "days_to_exam": 7
    },
    {
        "name": "Normalization",
        "average_previous_score": 60,
        "latest_score": 55,
        "score_trend": -5,
        "attempt_count": 2,
        "quiz_accuracy": 0.60,
        "average_response_time": 40,
        "study_completion_rate": 0.65,
        "topic_difficulty": 4,
        "days_to_exam": 2
    }
]


def analyse_topic(topic):

    input_data = pd.DataFrame(
        [{feature: topic[feature] for feature in FEATURES}],
        columns=FEATURES
    )

    risk = model.predict_proba(input_data)[0][1]

    priority = calculate_priority(
        risk,
        topic["topic_difficulty"],
        topic["days_to_exam"]
    )

    return {
        "name": topic["name"],
        "risk": round(risk * 100, 2),
        "priority": round(priority, 4),
        "level": get_priority_level(priority)
    }


def _ensure_password_reset_table(connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            token_hash TEXT PRIMARY KEY,
            account_role TEXT NOT NULL
                CHECK(account_role IN ('student', 'admin')),
            account_id INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            expires_at INTEGER NOT NULL,
            used_at INTEGER
        )
    """)
    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_password_reset_account
        ON password_reset_tokens(account_role, account_id, created_at)
    """)
    connection.commit()


def _admin_delete_csrf_token():
    token = session.get("admin_delete_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["admin_delete_csrf_token"] = token
    return token


def _delete_student_records(connection, student_id):
    cursor = connection.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
    tables = {row[0] for row in cursor.fetchall()}

    def delete_if_present(table, statement, parameters):
        if table in tables:
            cursor.execute(statement, parameters)

    delete_if_present(
        "password_reset_tokens",
        "DELETE FROM password_reset_tokens "
        "WHERE account_role = 'student' AND account_id = ?",
        (student_id,)
    )
    delete_if_present(
        "quiz_responses",
        """
        DELETE FROM quiz_responses
        WHERE quiz_attempt_id IN (
            SELECT quiz_attempt_id FROM quiz_attempts WHERE student_id = ?
        )
        OR question_id IN (
            SELECT qq.question_id
            FROM quiz_questions qq
            JOIN topics t ON t.topic_id = qq.topic_id
            JOIN subjects s ON s.subject_id = t.subject_id
            WHERE s.student_id = ?
        )
        """,
        (student_id, student_id)
    )
    delete_if_present(
        "rescheduling_history",
        "DELETE FROM rescheduling_history WHERE student_id = ?",
        (student_id,)
    )

    for table in ("assessments", "predictions", "practice_attempts"):
        delete_if_present(
            table,
            "DELETE FROM {} WHERE student_id = ?".format(table),
            (student_id,)
        )

    delete_if_present(
        "quiz_attempts",
        "DELETE FROM quiz_attempts WHERE student_id = ?",
        (student_id,)
    )
    delete_if_present(
        "study_sessions",
        "DELETE FROM study_sessions WHERE student_id = ?",
        (student_id,)
    )
    delete_if_present(
        "quiz_questions",
        """
        DELETE FROM quiz_questions
        WHERE topic_id IN (
            SELECT t.topic_id
            FROM topics t
            JOIN subjects s ON s.subject_id = t.subject_id
            WHERE s.student_id = ?
        )
        """,
        (student_id,)
    )

    for table in (
        "student_preferred_days",
        "student_availability",
        "student_study_preferences",
        "student_gate_profiles",
    ):
        delete_if_present(
            table,
            "DELETE FROM {} WHERE student_id = ?".format(table),
            (student_id,)
        )

    delete_if_present(
        "topics",
        """
        DELETE FROM topics
        WHERE subject_id IN (
            SELECT subject_id FROM subjects WHERE student_id = ?
        )
        """,
        (student_id,)
    )
    delete_if_present(
        "subjects",
        "DELETE FROM subjects WHERE student_id = ?",
        (student_id,)
    )
    cursor.execute(
        "DELETE FROM students WHERE student_id = ?",
        (student_id,)
    )
    if cursor.rowcount != 1:
        raise LookupError("Student record was not deleted.")


def _password_reset_log(diagnostic_id, level, message):
    log_message = "Password reset diagnostic {}: {}".format(
        diagnostic_id,
        message
    )
    getattr(app.logger, level)(log_message)


def _get_password_reset_settings(local_base_url, diagnostic_id):
    username = os.getenv("SMTP_USERNAME", "").strip()
    from_address = (
        os.getenv("SMTP_FROM_ADDRESS", "").strip()
        or username
    )
    public_base_url = os.getenv("PUBLIC_BASE_URL", "").strip()
    settings = {
        "host": os.getenv("SMTP_HOST", "smtp.gmail.com").strip().lower(),
        "username": username,
        "password": os.getenv("SMTP_PASSWORD", ""),
        "from_address": from_address,
        "from_address_source": (
            "SMTP_FROM_ADDRESS"
            if os.getenv("SMTP_FROM_ADDRESS", "").strip()
            else "SMTP_USERNAME fallback"
        ),
    }

    missing_settings = [
        setting_name
        for setting_name, value in (
            ("SMTP_HOST", settings["host"]),
            ("SMTP_USERNAME", settings["username"]),
            ("SMTP_PASSWORD", settings["password"])
        )
        if not value
    ]
    if missing_settings:
        _password_reset_log(
            diagnostic_id,
            "error",
            "configuration is missing {}.".format(
                ", ".join(missing_settings)
            )
        )
        return None

    if settings["host"] != "smtp.gmail.com":
        _password_reset_log(
            diagnostic_id,
            "error",
            "SMTP_HOST must be smtp.gmail.com."
        )
        return None

    try:
        settings["port"] = int(os.getenv("SMTP_PORT", "587").strip() or "587")
    except ValueError:
        _password_reset_log(
            diagnostic_id,
            "error",
            "SMTP_PORT is not a valid number."
        )
        return None

    if settings["port"] != 587:
        _password_reset_log(
            diagnostic_id,
            "error",
            "Gmail requires STARTTLS on port 587."
        )
        return None

    if not public_base_url:
        try:
            local_url = urlsplit(local_base_url)
        except ValueError:
            _password_reset_log(
                diagnostic_id,
                "error",
                "local application URL is invalid."
            )
            return None

        if local_url.hostname not in ("localhost", "127.0.0.1", "::1"):
            _password_reset_log(
                diagnostic_id,
                "error",
                "PUBLIC_BASE_URL is required outside local development."
            )
            return None
        public_base_url = local_base_url.rstrip("/")

    settings["public_base_url"] = public_base_url
    try:
        parsed_base_url = urlsplit(settings["public_base_url"])
        base_url_port = parsed_base_url.port
    except ValueError:
        _password_reset_log(
            diagnostic_id,
            "error",
            "PUBLIC_BASE_URL is invalid."
        )
        return None

    if (
        parsed_base_url.scheme not in ("http", "https")
        or not parsed_base_url.netloc
        or not parsed_base_url.hostname
        or (
            base_url_port is not None
            and not 1 <= base_url_port <= 65535
        )
        or parsed_base_url.query
        or parsed_base_url.fragment
        or parsed_base_url.username
        or parsed_base_url.password
        or (
            parsed_base_url.scheme != "https"
            and parsed_base_url.hostname not in ("localhost", "127.0.0.1", "::1")
        )
    ):
        _password_reset_log(
            diagnostic_id,
            "error",
            "PUBLIC_BASE_URL must use HTTPS outside localhost development."
        )
        return None

    return settings


def _send_password_reset_email(
    recipient,
    reset_url,
    settings,
    diagnostic_id
):
    message = EmailMessage()
    message["Subject"] = "Reset your Adaptive Study Planner password"
    message["From"] = settings["from_address"]
    message["To"] = recipient
    _password_reset_log(
        diagnostic_id,
        "warning",
        "message sender selected from {}; recipient selected from matched "
        "account record (values redacted).".format(
            settings["from_address_source"]
        )
    )
    message.set_content(
        "Use this link to reset your Adaptive Study Planner password:\n\n"
        f"{reset_url}\n\n"
        "This link expires in 30 minutes and can only be used once. "
        "If you did not request a password reset, you can ignore this email."
    )

    context = ssl.create_default_context()
    _password_reset_log(
        diagnostic_id,
        "warning",
        "opening Gmail SMTP connection."
    )
    with smtplib.SMTP(
        settings["host"],
        settings["port"],
        timeout=20
    ) as server:
        _password_reset_log(
            diagnostic_id,
            "warning",
            "SMTP connection established."
        )
        server.ehlo()
        _password_reset_log(
            diagnostic_id,
            "warning",
            "starting STARTTLS."
        )
        server.starttls(context=context)
        _password_reset_log(
            diagnostic_id,
            "warning",
            "STARTTLS established."
        )
        server.ehlo()
        _password_reset_log(
            diagnostic_id,
            "warning",
            "authenticating with SMTP."
        )
        server.login(settings["username"], settings["password"])
        _password_reset_log(
            diagnostic_id,
            "warning",
            "SMTP authentication succeeded."
        )
        _password_reset_log(
            diagnostic_id,
            "warning",
            "sending reset message."
        )
        refused_recipients = server.send_message(message)
        if refused_recipients:
            _password_reset_log(
                diagnostic_id,
                "error",
                "SMTP refused {} recipient(s); addresses redacted.".format(
                    len(refused_recipients)
                )
            )
            raise smtplib.SMTPRecipientsRefused(
                list(refused_recipients)
            )
        _password_reset_log(
            diagnostic_id,
            "warning",
            "SMTP accepted the message for delivery."
        )


@app.route("/login", methods=["GET", "POST"])
def login():

    message = ""

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()

        try:
            initialize_gate_curriculum(connection)
            cursor = connection.cursor()

            # Check student account
            cursor.execute("""
                SELECT student_id, name, email, password_hash
                FROM students
                WHERE email = ?
            """, (email,))

            student = cursor.fetchone()

            if student and student[3]:

                if check_password_hash(student[3], password):

                    session.clear()
                    session["student_id"] = student[0]
                    session["student_name"] = student[1]
                    session["role"] = "student"
                    cursor.execute("""
                        SELECT 1
                        FROM student_gate_profiles
                        WHERE student_id = ?
                    """, (student[0],))
                    profile_exists = cursor.fetchone() is not None

                    return redirect(
                        url_for(
                            "student_curriculum" if profile_exists else "gate_profile",
                            student_id=student[0]
                        )
                    )

            # Check admin account
            cursor.execute("""
                SELECT admin_id, name, email, password_hash
                FROM admins
                WHERE email = ?
            """, (email,))

            admin = cursor.fetchone()

            if admin and check_password_hash(admin[3], password):

                session.clear()
                session["admin_id"] = admin[0]
                session["admin_name"] = admin[1]
                session["role"] = "admin"

                return redirect(url_for("admin_dashboard"))

            message = "Invalid email address or password."

        finally:
            connection.close()

    return render_template("login.html", message=message)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "GET":
        return render_template("forgot_password.html", message="")

    diagnostic_id = secrets.token_hex(4)
    _password_reset_log(
        diagnostic_id,
        "warning",
        "POST /forgot-password entered."
    )
    environment_presence = " ".join(
        "{}={}".format(
            setting_name,
            "set" if os.getenv(setting_name) else "missing"
        )
        for setting_name in (
            "SMTP_HOST",
            "SMTP_PORT",
            "SMTP_USERNAME",
            "SMTP_PASSWORD",
            "SMTP_FROM_ADDRESS",
            "PUBLIC_BASE_URL"
        )
    )
    _password_reset_log(
        diagnostic_id,
        "warning",
        "environment presence {}.".format(environment_presence)
    )

    account_role = request.form.get("account_role", "").strip().lower()
    email = request.form.get("email", "").strip().lower()
    if (
        account_role not in ("student", "admin")
        or not email
        or len(email) > 254
    ):
        _password_reset_log(
            diagnostic_id,
            "warning",
            "request rejected for invalid form fields."
        )
        return render_template(
            "forgot_password.html",
            message="Choose an account type and enter your email address."
        ), 400

    settings = _get_password_reset_settings(
        request.host_url,
        diagnostic_id
    )
    if settings is None:
        _password_reset_log(
            diagnostic_id,
            "warning",
            "SMTP configuration validation failed."
        )
        return render_template(
            "forgot_password.html",
            message=(
                "Password reset email is not configured. "
                "Please contact the system administrator."
            )
        ), 503

    _password_reset_log(
        diagnostic_id,
        "warning",
        "SMTP configuration validated; Gmail STARTTLS port 587 selected."
    )
    message = (
        "If an account matches and email delivery is available, a reset link "
        "will be sent. If you do not receive one, contact the system administrator."
    )
    status_code = 200
    connection = get_connection()

    try:
        _ensure_password_reset_table(connection)
        cursor = connection.cursor()
        if account_role == "student":
            cursor.execute(
                "SELECT student_id FROM students WHERE email = ?",
                (email,)
            )
        else:
            cursor.execute(
                "SELECT admin_id FROM admins WHERE email = ?",
                (email,)
            )

        account = cursor.fetchone()
        _password_reset_log(
            diagnostic_id,
            "warning",
            "account lookup for {}: {}.".format(
                account_role,
                "found" if account is not None else "not found"
            )
        )
        if account is not None:
            now = int(time.time())
            account_id = account[0]
            cursor.execute(
                "DELETE FROM password_reset_tokens WHERE expires_at <= ?",
                (now,)
            )
            cursor.execute("""
                SELECT 1
                FROM password_reset_tokens
                WHERE account_role = ?
                  AND account_id = ?
                  AND created_at > ?
                LIMIT 1
            """, (
                account_role,
                account_id,
                now - 60
            ))
            recently_requested = cursor.fetchone() is not None
            _password_reset_log(
                diagnostic_id,
                "warning",
                "recent-request cooldown {}.".format(
                    "active" if recently_requested else "clear"
                )
            )

            if not recently_requested:
                token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(
                    token.encode("utf-8")
                ).hexdigest()
                cursor.execute("""
                    INSERT INTO password_reset_tokens (
                        token_hash,
                        account_role,
                        account_id,
                        created_at,
                        expires_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    token_hash,
                    account_role,
                    account_id,
                    now,
                    now + 30 * 60
                ))
                connection.commit()

                reset_path = url_for("reset_password", token=token)
                reset_url = urljoin(
                    settings["public_base_url"].rstrip("/") + "/",
                    reset_path.lstrip("/")
                )
                try:
                    _password_reset_log(
                        diagnostic_id,
                        "warning",
                        "calling email sender."
                    )
                    _send_password_reset_email(
                        email,
                        reset_url,
                        settings,
                        diagnostic_id
                    )
                except (smtplib.SMTPException, OSError, ValueError) as error:
                    cursor.execute(
                        "DELETE FROM password_reset_tokens WHERE token_hash = ?",
                        (token_hash,)
                    )
                    connection.commit()
                    _password_reset_log(
                        diagnostic_id,
                        "error",
                        "email delivery failed ({}).".format(
                            type(error).__name__
                        )
                    )
                    message = (
                        "If an account matches and email delivery is available, "
                        "a reset link will be sent. If you do not receive one, "
                        "contact the system administrator."
                    )
                else:
                    _password_reset_log(
                        diagnostic_id,
                        "warning",
                        "email sender completed."
                    )
                    cursor.execute("""
                        UPDATE password_reset_tokens
                        SET used_at = ?
                        WHERE account_role = ?
                          AND account_id = ?
                          AND token_hash != ?
                          AND used_at IS NULL
                    """, (
                        now,
                        account_role,
                        account_id,
                        token_hash
                    ))
                    connection.commit()
            else:
                _password_reset_log(
                    diagnostic_id,
                    "warning",
                    "email sender skipped by cooldown."
                )
        else:
            _password_reset_log(
                diagnostic_id,
                "warning",
                "email sender skipped; account lookup did not match."
            )
    finally:
        connection.close()

    return render_template(
        "forgot_password.html",
        message=message,
        account_role=account_role,
        email=email
    ), status_code


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    if not token or len(token) > 128:
        return render_template(
            "reset_password.html",
            valid_token=False,
            message="This password reset link is invalid or has expired."
        ), 400

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    connection = get_connection()
    success = False
    valid_token = False
    message = ""
    status_code = 200

    try:
        _ensure_password_reset_table(connection)
        cursor = connection.cursor()

        if request.method == "POST":
            connection.execute("BEGIN IMMEDIATE")

        now = int(time.time())
        cursor.execute("""
            SELECT account_role, account_id
            FROM password_reset_tokens
            WHERE token_hash = ?
              AND used_at IS NULL
              AND expires_at > ?
        """, (token_hash, now))
        token_record = cursor.fetchone()
        valid_token = token_record is not None

        if not valid_token:
            message = "This password reset link is invalid or has expired."
            status_code = 400
            if request.method == "POST":
                connection.rollback()
        elif request.method == "POST":
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if len(password) < 8:
                message = "Password must contain at least 8 characters."
                connection.rollback()
            elif password != confirm_password:
                message = "Passwords do not match."
                connection.rollback()
            else:
                account_role, account_id = token_record
                password_hash = generate_password_hash(password)
                if account_role == "student":
                    cursor.execute(
                        "UPDATE students SET password_hash = ? WHERE student_id = ?",
                        (password_hash, account_id)
                    )
                else:
                    cursor.execute(
                        "UPDATE admins SET password_hash = ? WHERE admin_id = ?",
                        (password_hash, account_id)
                    )

                if cursor.rowcount != 1:
                    connection.rollback()
                    valid_token = False
                    message = (
                        "This password reset link is invalid or has expired."
                    )
                    status_code = 400
                else:
                    cursor.execute("""
                        UPDATE password_reset_tokens
                        SET used_at = ?
                        WHERE account_role = ?
                          AND account_id = ?
                          AND used_at IS NULL
                    """, (now, account_role, account_id))
                    connection.commit()
                    success = True
    finally:
        connection.close()

    if success:
        flash("Your password has been updated. You can now sign in.", "success")
        return redirect(url_for("login"))

    return render_template(
        "reset_password.html",
        valid_token=valid_token,
        message=message,
        token=token
    ), status_code


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


@app.route(
    "/student/<int:student_id>/delete-account",
    methods=["GET", "POST"]
)
@student_required
def delete_student_account(student_id):

    if session.get("student_id") != student_id:
        abort(403)

    if (
        request.method == "POST"
        and request.form.get("confirm_delete") != "yes"
    ):
        abort(400)

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT student_id, name, email FROM students WHERE student_id = ?",
            (student_id,)
        )
        student = cursor.fetchone()

        if student is None:
            session.clear()
            flash("Your student account could not be found.", "error")
            return redirect(url_for("login"))

        if request.method == "GET":
            return render_template(
                "delete_student_account.html",
                student=student
            )

        _ensure_password_reset_table(connection)
        _delete_student_records(connection, student_id)
        connection.commit()
    finally:
        connection.close()

    session.clear()
    flash(
        "Your account and personal study data have been deleted.",
        "success"
    )
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register(admin_mode=False):
    connection = get_connection()
    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()
        cursor.execute("""
            SELECT paper_id, paper_code, paper_name, curriculum_ready
            FROM gate_papers
            WHERE active = 1
            ORDER BY paper_code
        """)
        papers = cursor.fetchall()

        if request.method == "POST":
            try:
                name = request.form.get("name", "").strip()
                email = request.form.get("email", "").strip().lower()
                password = request.form.get("password", "")
                confirm_password = request.form.get("confirm_password", "")
                if not name or len(name) > 100:
                    raise ValueError("Enter your full name (up to 100 characters).")
                if not email or len(email) > 254:
                    raise ValueError("Enter a valid email address.")
                if len(password) < 8:
                    raise ValueError("Password must contain at least 8 characters.")
                if password != confirm_password:
                    raise ValueError("Passwords do not match.")

                profile = _read_gate_profile_form(request.form)
                cursor.execute("""
                    SELECT p.paper_id
                    FROM gate_papers p
                    WHERE p.paper_id = ? AND p.active = 1
                """, (profile["paper_id"],))
                paper = cursor.fetchone()
                if paper is None:
                    raise ValueError("Select an available GATE paper.")

                cursor.execute("""
                    INSERT INTO students (
                        name, email, password_hash
                    )
                    VALUES (?, ?, ?)
                """, (
                    name,
                    email,
                    generate_password_hash(password)
                ))
                student_id = cursor.lastrowid
                allocated_subjects, allocated_topics = _save_gate_profile(
                    connection,
                    student_id,
                    paper[0],
                    profile
                )
                connection.commit()
                flash(
                    "Account created. {} subjects and {} topics allocated.".format(
                        allocated_subjects, allocated_topics
                    ),
                    "success"
                )
                if admin_mode:
                    return redirect(url_for("students"))
                session.clear()
                session["student_id"] = student_id
                session["student_name"] = name
                session["role"] = "student"
                return redirect(url_for(
                    "student_curriculum",
                    student_id=student_id
                ))
            except ValueError as error:
                connection.rollback()
                message = str(error)
            except Exception as error:
                connection.rollback()
                if "UNIQUE constraint failed" in str(error):
                    message = "This email is already registered."
                else:
                    app.logger.exception("GATE registration failed.")
                    message = "Registration failed. Please try again."
        else:
            message = ""
    finally:
        connection.close()

    return render_template(
        "admin_add_student.html" if admin_mode else "register.html",
        message=message,
        papers=papers,
        today=date.today().isoformat(),
        target_year=date.today().year
    )


def _read_gate_profile_form(form):
    allowed_times = ("Morning", "Afternoon", "Evening", "Night", "Flexible")
    allowed_levels = ("Beginner", "Intermediate", "Advanced")
    allowed_days = (
        "Monday", "Tuesday", "Wednesday", "Thursday",
        "Friday", "Saturday", "Sunday"
    )

    try:
        paper_id = int(form.get("paper_id", ""))
        target_year = int(form.get("target_exam_year", ""))
        daily_hours = float(form.get("daily_study_hours", ""))
    except (TypeError, ValueError):
        raise ValueError("Select a GATE paper, target year, and daily study hours.")

    if target_year < date.today().year:
        raise ValueError("Target GATE year cannot be in the past.")
    if not math.isfinite(daily_hours) or not 0.5 <= daily_hours <= 24:
        raise ValueError("Daily study hours must be between 0.5 and 24.")

    target_exam_date = form.get("target_exam_date", "").strip() or None
    preparation_start_date = form.get("preparation_start_date", "").strip() or None
    try:
        exam_date = date.fromisoformat(target_exam_date) if target_exam_date else None
        start_date = (
            date.fromisoformat(preparation_start_date)
            if preparation_start_date else None
        )
    except ValueError:
        raise ValueError("Enter valid preparation and target exam dates.")
    if exam_date and exam_date.year != target_year:
        raise ValueError("Target exam date must be in the selected GATE year.")
    if exam_date and start_date and start_date > exam_date:
        raise ValueError("Preparation start date must be before the exam date.")

    phone_number = form.get("phone_number", "").strip()
    if not 7 <= len(phone_number) <= 24 or not all(
        character.isdigit() or character in " +-()."
        for character in phone_number
    ):
        raise ValueError("Enter a valid phone number.")

    preferred_time = form.get("preferred_study_time", "")
    preparation_level = form.get("preparation_level", "")
    if preferred_time not in allowed_times:
        raise ValueError("Select a preferred study time.")
    if preparation_level not in allowed_levels:
        raise ValueError("Select your current preparation level.")

    previous_attempt = form.get("previous_attempt", "")
    if previous_attempt not in ("Yes", "No"):
        raise ValueError("Select whether you have attempted GATE before.")
    previous_score_text = form.get("previous_score", "").strip()
    previous_score = None
    if previous_score_text:
        if previous_attempt != "Yes":
            raise ValueError("A previous score requires a previous GATE attempt.")
        try:
            previous_score = float(previous_score_text)
        except ValueError:
            raise ValueError("Previous GATE score must be numeric.")
        if not math.isfinite(previous_score) or not 0 <= previous_score <= 1000:
            raise ValueError("Previous GATE score must be between 0 and 1000.")

    selected_days = set(form.getlist("preferred_days"))
    if not selected_days or not selected_days.issubset(set(allowed_days)):
        raise ValueError("Select at least one valid study day.")

    return {
        "paper_id": paper_id,
        "phone_number": phone_number,
        "target_exam_year": target_year,
        "target_exam_date": target_exam_date,
        "preparation_start_date": preparation_start_date,
        "daily_study_hours": daily_hours,
        "preferred_study_time": preferred_time,
        "preparation_level": preparation_level,
        "previous_attempt": int(previous_attempt == "Yes"),
        "previous_score": previous_score,
        "preferred_days": [day for day in allowed_days if day in selected_days],
    }


def _clear_student_preparation_data(connection, student_id):
    cursor = connection.cursor()
    cursor.execute("""
        DELETE FROM quiz_responses
        WHERE quiz_attempt_id IN (
            SELECT quiz_attempt_id FROM quiz_attempts WHERE student_id = ?
        )
    """, (student_id,))
    cursor.execute("DELETE FROM quiz_attempts WHERE student_id = ?", (student_id,))
    cursor.execute("""
        DELETE FROM quiz_questions
        WHERE topic_id IN (
            SELECT t.topic_id FROM topics t
            JOIN subjects s ON s.subject_id = t.subject_id
            WHERE s.student_id = ?
        )
    """, (student_id,))
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    )
    existing_tables = {row[0] for row in cursor.fetchall()}
    for table in (
        "assessments",
        "predictions",
        "practice_attempts",
        "rescheduling_history",
        "study_sessions",
    ):
        if table in existing_tables:
            cursor.execute(
                "DELETE FROM {} WHERE student_id = ?".format(table),
                (student_id,)
            )
    cursor.execute("""
        DELETE FROM topics
        WHERE subject_id IN (SELECT subject_id FROM subjects WHERE student_id = ?)
    """, (student_id,))
    cursor.execute("DELETE FROM subjects WHERE student_id = ?", (student_id,))
    cursor.execute("DELETE FROM student_availability WHERE student_id = ?", (student_id,))
    cursor.execute(
        "DELETE FROM student_study_preferences WHERE student_id = ?",
        (student_id,)
    )


def _save_gate_profile(connection, student_id, paper_id, profile):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT paper_id FROM student_gate_profiles WHERE student_id = ?
    """, (student_id,))
    existing_profile = cursor.fetchone()
    if existing_profile is None or existing_profile[0] != paper_id:
        _clear_student_preparation_data(connection, student_id)

    cursor.execute("""
        SELECT gp.curriculum_scheme_id, d.department_id
        FROM gate_papers gp
        JOIN departments d ON d.department_code = 'GATE'
        WHERE gp.paper_id = ? AND gp.active = 1
    """, (paper_id,))
    paper = cursor.fetchone()
    if paper is None:
        raise ValueError("Selected GATE paper is no longer available.")
    scheme_id, department_id = paper
    cursor.execute("""
        INSERT INTO student_gate_profiles (
            student_id, paper_id, phone_number, target_exam_year,
            target_exam_date, preparation_start_date, daily_study_hours,
            preferred_study_time, preparation_level, previous_attempt,
            previous_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(student_id) DO UPDATE SET
            paper_id = excluded.paper_id,
            phone_number = excluded.phone_number,
            target_exam_year = excluded.target_exam_year,
            target_exam_date = excluded.target_exam_date,
            preparation_start_date = excluded.preparation_start_date,
            daily_study_hours = excluded.daily_study_hours,
            preferred_study_time = excluded.preferred_study_time,
            preparation_level = excluded.preparation_level,
            previous_attempt = excluded.previous_attempt,
            previous_score = excluded.previous_score
    """, (
        student_id,
        paper_id,
        profile["phone_number"],
        profile["target_exam_year"],
        profile["target_exam_date"],
        profile["preparation_start_date"],
        profile["daily_study_hours"],
        profile["preferred_study_time"],
        profile["preparation_level"],
        profile["previous_attempt"],
        profile["previous_score"],
    ))
    cursor.execute(
        "DELETE FROM student_availability WHERE student_id = ?",
        (student_id,)
    )
    cursor.execute(
        "DELETE FROM student_study_preferences WHERE student_id = ?",
        (student_id,)
    )
    cursor.execute(
        "DELETE FROM student_preferred_days WHERE student_id = ?",
        (student_id,)
    )
    cursor.executemany("""
        INSERT INTO student_preferred_days (student_id, day_of_week)
        VALUES (?, ?)
    """, [(student_id, day) for day in profile["preferred_days"]])

    time_ranges = {
        "Morning": ("06:00", "12:00"),
        "Afternoon": ("12:00", "17:00"),
        "Evening": ("17:00", "21:00"),
        "Night": ("21:00", "23:59"),
        "Flexible": ("07:00", "21:00"),
    }
    start_time, end_time = time_ranges[profile["preferred_study_time"]]
    cursor.execute("""
        INSERT INTO student_study_preferences (
            student_id, max_daily_minutes, preferred_session_minutes,
            break_minutes
        )
        VALUES (?, ?, 45, 10)
    """, (student_id, round(profile["daily_study_hours"] * 60)))
    cursor.executemany("""
        INSERT INTO student_availability (
            student_id, day_of_week, start_time, end_time
        )
        VALUES (?, ?, ?, ?)
    """, [
        (student_id, day, start_time, end_time)
        for day in profile["preferred_days"]
    ])

    cursor.execute("""
        SELECT curriculum_subject_id, subject_name
        FROM curriculum_subjects
        WHERE scheme_id = ? AND department_id = ? AND semester = 1
          AND is_elective = 0
        ORDER BY subject_code
    """, (scheme_id, department_id))
    curriculum_subjects = cursor.fetchall()
    allocated_topics = 0
    for curriculum_subject_id, subject_name in curriculum_subjects:
        cursor.execute("""
            SELECT subject_id
            FROM subjects
            WHERE student_id = ? AND curriculum_subject_id = ?
        """, (student_id, curriculum_subject_id))
        existing_subject = cursor.fetchone()
        if existing_subject:
            subject_id = existing_subject[0]
            cursor.execute(
                "UPDATE subjects SET subject_name = ?, exam_date = ? "
                "WHERE subject_id = ?",
                (subject_name, profile["target_exam_date"], subject_id)
            )
        else:
            cursor.execute("""
                INSERT INTO subjects (
                    student_id, subject_name, exam_date, curriculum_subject_id
                )
                VALUES (?, ?, ?, ?)
            """, (
                student_id,
                subject_name,
                profile["target_exam_date"],
                curriculum_subject_id
            ))
            subject_id = cursor.lastrowid
        cursor.execute("""
            SELECT curriculum_topic_id, topic_name, difficulty
            FROM curriculum_topics
            WHERE curriculum_subject_id = ?
            ORDER BY module_number, curriculum_topic_id
        """, (curriculum_subject_id,))
        for curriculum_topic_id, topic_name, difficulty in cursor.fetchall():
            cursor.execute("""
                SELECT topic_id
                FROM topics
                WHERE subject_id = ? AND curriculum_topic_id = ?
            """, (subject_id, curriculum_topic_id))
            existing_topic = cursor.fetchone()
            if existing_topic:
                topic_id = existing_topic[0]
            else:
                cursor.execute("""
                    INSERT INTO topics (
                        subject_id, topic_name, difficulty, curriculum_topic_id
                    )
                    VALUES (?, ?, ?, ?)
                """, (subject_id, topic_name, difficulty, curriculum_topic_id))
                topic_id = cursor.lastrowid
            allocated_topics += 1
            _seed_if_quiz_ready(
                connection, topic_id, curriculum_topic_id, subject_name
            )

    return len(curriculum_subjects), allocated_topics


def _seed_if_quiz_ready(connection, topic_id, curriculum_topic_id, subject_name):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT ct.topic_name, ct.curriculum_subject_id,
               COUNT(DISTINCT CASE
                   WHEN other_topic.curriculum_topic_id != ct.curriculum_topic_id
                   THEN other_subtopic.subtopic_name
               END)
        FROM curriculum_topics ct
        LEFT JOIN curriculum_topics other_topic
            ON other_topic.curriculum_subject_id = ct.curriculum_subject_id
        LEFT JOIN curriculum_subtopics other_subtopic
            ON other_subtopic.curriculum_topic_id =
               other_topic.curriculum_topic_id
        WHERE ct.curriculum_topic_id = ?
        GROUP BY ct.curriculum_topic_id
    """, (curriculum_topic_id,))
    row = cursor.fetchone()
    if row is None:
        raise ValueError("GATE curriculum topic is missing.")
    if row[2] >= 3:
        seed_quiz_questions_for_topic(
            connection,
            topic_id,
            curriculum_topic_id=curriculum_topic_id,
            topic_name=row[0],
            subject_name=subject_name
        )


def _sync_gate_subject(connection, curriculum_subject_id):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT gp.paper_id, cs.subject_name
        FROM curriculum_subjects cs
        JOIN gate_papers gp ON gp.curriculum_scheme_id = cs.scheme_id
        WHERE cs.curriculum_subject_id = ? AND gp.active = 1
    """, (curriculum_subject_id,))
    subject = cursor.fetchone()
    if subject is None:
        raise ValueError("GATE curriculum subject is missing.")
    paper_id, subject_name = subject
    cursor.execute("""
        SELECT sgp.student_id, sgp.target_exam_date
        FROM student_gate_profiles sgp
        WHERE sgp.paper_id = ?
    """, (paper_id,))
    students = cursor.fetchall()
    cursor.execute("""
        SELECT curriculum_topic_id, topic_name, difficulty
        FROM curriculum_topics
        WHERE curriculum_subject_id = ?
        ORDER BY module_number, curriculum_topic_id
    """, (curriculum_subject_id,))
    curriculum_topics = cursor.fetchall()

    for student_id, target_exam_date in students:
        cursor.execute("""
            SELECT subject_id
            FROM subjects
            WHERE student_id = ? AND curriculum_subject_id = ?
        """, (student_id, curriculum_subject_id))
        allocated_subject = cursor.fetchone()
        if allocated_subject:
            subject_id = allocated_subject[0]
            cursor.execute("""
                UPDATE subjects
                SET subject_name = ?, exam_date = ?
                WHERE subject_id = ?
            """, (subject_name, target_exam_date, subject_id))
        else:
            cursor.execute("""
                INSERT INTO subjects (
                    student_id, subject_name, exam_date, curriculum_subject_id
                )
                VALUES (?, ?, ?, ?)
            """, (
                student_id,
                subject_name,
                target_exam_date,
                curriculum_subject_id
            ))
            subject_id = cursor.lastrowid

        for curriculum_topic_id, topic_name, difficulty in curriculum_topics:
            cursor.execute("""
                SELECT topic_id
                FROM topics
                WHERE subject_id = ? AND curriculum_topic_id = ?
            """, (subject_id, curriculum_topic_id))
            allocated_topic = cursor.fetchone()
            if allocated_topic:
                topic_id = allocated_topic[0]
                cursor.execute("""
                    UPDATE topics SET topic_name = ?, difficulty = ?
                    WHERE topic_id = ?
                """, (topic_name, difficulty, topic_id))
            else:
                cursor.execute("""
                    INSERT INTO topics (
                        subject_id, topic_name, difficulty, curriculum_topic_id
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    subject_id,
                    topic_name,
                    difficulty,
                    curriculum_topic_id
                ))
                topic_id = cursor.lastrowid
            _seed_if_quiz_ready(
                connection, topic_id, curriculum_topic_id, subject_name
            )


@app.route("/student/<int:student_id>/gate-profile", methods=["GET", "POST"])
@student_required
def gate_profile(student_id):
    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()
    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()
        cursor.execute("""
            SELECT paper_id, paper_code, paper_name, curriculum_ready
            FROM gate_papers
            WHERE active = 1
            ORDER BY paper_code
        """)
        papers = cursor.fetchall()
        cursor.execute("""
            SELECT paper_id, phone_number, target_exam_year, target_exam_date,
                   preparation_start_date, daily_study_hours,
                   preferred_study_time, preparation_level, previous_attempt,
                   previous_score
            FROM student_gate_profiles
            WHERE student_id = ?
        """, (student_id,))
        profile_row = cursor.fetchone()
        cursor.execute("""
            SELECT day_of_week
            FROM student_preferred_days
            WHERE student_id = ?
        """, (student_id,))
        preferred_days = {row[0] for row in cursor.fetchall()}
        if request.method == "POST":
            try:
                profile = _read_gate_profile_form(request.form)
                subjects, topics = _save_gate_profile(
                    connection,
                    student_id,
                    profile["paper_id"],
                    profile
                )
                connection.commit()
                flash(
                    "GATE profile saved. {} subjects and {} topics allocated.".format(
                        subjects, topics
                    ),
                    "success"
                )
                return redirect(url_for(
                    "student_curriculum",
                    student_id=student_id
                ))
            except ValueError as error:
                connection.rollback()
                message = str(error)
            except Exception:
                connection.rollback()
                app.logger.exception("GATE profile update failed.")
                message = "Unable to update your GATE profile. Please try again."
        else:
            message = ""
    finally:
        connection.close()

    return render_template(
        "gate_profile.html",
        student_name=session.get("student_name"),
        papers=papers,
        profile=profile_row,
        preferred_days=preferred_days,
        message=message,
        today=date.today().isoformat(),
        target_year=date.today().year
    )


@app.route("/admin/students/new", methods=["GET", "POST"])
@admin_required
def admin_add_student():
    return register(admin_mode=True)


# =====================================
# MAIN DASHBOARD
# =====================================

@app.route("/")
def landing_page():
    return redirect(url_for("login"))


@app.route("/overview")
@admin_required
def home():

    connection = get_connection()

    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()

        # Dashboard statistics
        cursor.execute("SELECT COUNT(*) FROM students")
        student_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM subjects")
        subject_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM topics")
        topic_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM predictions")
        prediction_count = cursor.fetchone()[0]

        # Retrieve students, subjects and topics
        cursor.execute("""
            SELECT
                st.student_id,
                st.name,
                gp.paper_code,
                sgp.target_exam_year,
                s.subject_id,
                s.subject_name,
                t.topic_id,
                t.topic_name,
                t.difficulty
            FROM students st
            LEFT JOIN student_gate_profiles sgp
                ON sgp.student_id = st.student_id
            LEFT JOIN gate_papers gp
                ON gp.paper_id = sgp.paper_id
            LEFT JOIN subjects s
                ON st.student_id = s.student_id
            LEFT JOIN topics t
                ON s.subject_id = t.subject_id
            ORDER BY st.student_id, s.subject_name, t.topic_name
        """)

        dashboard_rows = cursor.fetchall()

        return render_template(
            "index.html",
            student_count=student_count,
            subject_count=subject_count,
            topic_count=topic_count,
            prediction_count=prediction_count,
            dashboard_rows=dashboard_rows
        )

    finally:
        connection.close()


# =====================================
# STUDENT CURRICULUM DASHBOARD
# =====================================

@app.route("/student/<int:student_id>/curriculum")
@student_required
def student_curriculum(student_id):

    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()

        # STUDENT INFORMATION
        cursor.execute("""
            SELECT
                s.student_id,
                s.name,
                s.email,
                gp.paper_code,
                gp.paper_name,
                sgp.target_exam_year,
                sgp.target_exam_date,
                sgp.daily_study_hours,
                sgp.preparation_level,
                gp.curriculum_ready
            FROM students s
            JOIN student_gate_profiles sgp
                ON sgp.student_id = s.student_id
            JOIN gate_papers gp
                ON gp.paper_id = sgp.paper_id
            WHERE s.student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if student is None:
            cursor.execute(
                "SELECT 1 FROM students WHERE student_id = ?",
                (student_id,)
            )
            if cursor.fetchone() is None:
                return "Student not found", 404
            return redirect(url_for("gate_profile", student_id=student_id))
        target_exam_date = (
            date.fromisoformat(str(student[6]))
            if student[6] else None
        )
        days_remaining = (
            max((target_exam_date - date.today()).days, 0)
            if target_exam_date else None
        )

        # SUBJECTS AND CURRICULUM PROGRESS
        cursor.execute("""
            SELECT
                sub.subject_id,
                sub.subject_name,
                cs.subject_code,
                cs.credits,
                COUNT(DISTINCT t.topic_id),
                COUNT(DISTINCT CASE
                    WHEN LOWER(ss.status) = 'completed'
                    THEN t.topic_id
                END)
            FROM subjects sub
            LEFT JOIN curriculum_subjects cs
                ON sub.curriculum_subject_id =
                   cs.curriculum_subject_id
            LEFT JOIN topics t
                ON sub.subject_id = t.subject_id
            LEFT JOIN study_sessions ss
                ON t.topic_id = ss.topic_id
                AND ss.student_id = sub.student_id
            WHERE sub.student_id = ?
            GROUP BY
                sub.subject_id,
                sub.subject_name,
                cs.subject_code,
                cs.credits
            ORDER BY sub.subject_name
        """, (student_id,))

        subjects = cursor.fetchall()

        total_subjects = len(subjects)
        total_topics = sum(row[4] for row in subjects)
        completed_topics = sum(row[5] for row in subjects)

        overall_progress = (
            completed_topics / total_topics * 100
            if total_topics > 0 else 0
        )

        cursor.execute("""
            SELECT t.topic_name, s.subject_name, a.score, a.total_marks,
                   a.assessment_date
            FROM assessments a
            JOIN topics t ON t.topic_id = a.topic_id
            JOIN subjects s ON s.subject_id = t.subject_id
            WHERE a.student_id = ? AND a.total_marks > 0
              AND a.assessment_id = (
                  SELECT a2.assessment_id
                  FROM assessments a2
                  WHERE a2.student_id = a.student_id
                    AND a2.topic_id = a.topic_id
                  ORDER BY a2.assessment_date DESC, a2.assessment_id DESC
                  LIMIT 1
              )
            ORDER BY a.assessment_date DESC, a.assessment_id DESC
        """, (student_id,))
        latest_topic_assessments = cursor.fetchall()
        weak_topics = [
            row for row in latest_topic_assessments
            if row[2] / row[3] < 0.5
        ]
        moderate_topics = [
            row for row in latest_topic_assessments
            if 0.5 <= row[2] / row[3] < 0.8
        ]
        strong_topics = [
            row for row in latest_topic_assessments
            if row[2] / row[3] >= 0.8
        ]

        # TODAY'S STUDY SCHEDULE
        today = date.today()

        cursor.execute("""
            SELECT
                ss.session_id,
                ss.start_time,
                ss.end_time,
                ss.duration_minutes,
                ss.status,
                t.topic_name,
                s.subject_name
            FROM study_sessions ss
            JOIN topics t
                ON ss.topic_id = t.topic_id
            JOIN subjects s
                ON t.subject_id = s.subject_id
            WHERE ss.student_id = ?
              AND ss.scheduled_date = ?
            ORDER BY ss.start_time
        """, (student_id, today.isoformat()))

        today_sessions = cursor.fetchall()

        total_today_sessions = len(today_sessions)

        completed_today_sessions = sum(
            1 for item in today_sessions
            if item[4] and item[4].lower() == "completed"
        )

        pending_today_sessions = sum(
            1 for item in today_sessions
            if item[4] and item[4].lower()
            in ("pending", "in progress")
        )

        # ML LEARNING-GAP ANALYSIS
        cursor.execute("""
            SELECT
                p.prediction_id,
                t.topic_name,
                s.subject_name,
                p.risk_probability,
                p.priority_score,
                p.priority_level,
                p.model_name,
                p.prediction_date
            FROM predictions p
            JOIN topics t
                ON p.topic_id = t.topic_id
            JOIN subjects s
                ON t.subject_id = s.subject_id
            WHERE p.student_id = ?
              AND p.prediction_id = (
                  SELECT p2.prediction_id
                  FROM predictions p2
                  WHERE p2.student_id = p.student_id
                    AND p2.topic_id = p.topic_id
                  ORDER BY
                      p2.prediction_date DESC,
                      p2.prediction_id DESC
                  LIMIT 1
              )
            ORDER BY p.risk_probability DESC
        """, (student_id,))

        learning_predictions = cursor.fetchall()

        # RISK STATISTICS
        total_predictions = len(learning_predictions)

        average_risk = (
            sum(row[3] for row in learning_predictions)
            / total_predictions * 100
            if total_predictions > 0 else 0
        )

        high_risk_count = sum(
            1 for row in learning_predictions
            if (row[5] or "").upper() == "HIGH"
        )

        medium_risk_count = sum(
            1 for row in learning_predictions
            if (row[5] or "").upper() == "MEDIUM"
        )

        low_risk_count = sum(
            1 for row in learning_predictions
            if (row[5] or "").upper() == "LOW"
        )

        # DISPLAY DASHBOARD
        return render_template(
            "student_curriculum.html",

            student=student,
            days_remaining=days_remaining,
            subjects=subjects,

            total_subjects=total_subjects,
            total_topics=total_topics,
            completed_topics=completed_topics,
            overall_progress=round(overall_progress, 1),
            weak_topics=weak_topics,
            moderate_topics=moderate_topics,
            strong_topics=strong_topics,
            latest_topic_assessments=latest_topic_assessments,

            today=today,
            today_sessions=today_sessions,
            total_today_sessions=total_today_sessions,
            completed_today_sessions=completed_today_sessions,
            pending_today_sessions=pending_today_sessions,

            learning_predictions=learning_predictions,
            total_predictions=total_predictions,
            average_risk=round(average_risk, 1),
            high_risk_count=high_risk_count,
            medium_risk_count=medium_risk_count,
            low_risk_count=low_risk_count
        )

    finally:
        connection.close()


@app.route(
    "/student/<int:student_id>/predictions/refresh",
    methods=["POST"]
)
@student_required
def refresh_student_predictions(student_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT t.topic_id
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            WHERE s.student_id = ?
            ORDER BY t.topic_id
        """, (student_id,))
        topic_ids = [row[0] for row in cursor.fetchall()]

        generated = 0
        skipped_topics = 0
        missing_features = set()

        for topic_id in topic_ids:
            features, missing = extract_features(
                connection=connection,
                student_id=student_id,
                topic_id=topic_id
            )

            if features is None:
                skipped_topics += 1
                missing_features.update(missing)
                continue

            missing_features.update(missing)
            risk = float(model.predict_proba(features)[0][1])
            difficulty = features["topic_difficulty"].iloc[0]
            days_to_exam = features["days_to_exam"].iloc[0]
            priority = calculate_priority(
                risk,
                difficulty,
                days_to_exam
            )
            level = get_priority_level(priority)

            cursor.execute("""
                INSERT INTO predictions (
                    student_id,
                    topic_id,
                    risk_probability,
                    priority_score,
                    priority_level,
                    model_name
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                student_id,
                topic_id,
                risk,
                float(priority),
                level,
                "Logistic Regression"
            ))
            generated += 1

        connection.commit()

        if generated:
            message = (
                f"Generated {generated} ML prediction(s) with Logistic Regression."
            )
            if skipped_topics:
                message += (
                    f" {skipped_topics} topic(s) were skipped because assessment "
                    f"history is missing."
                )
            if missing_features and not skipped_topics:
                message += (
                    " Optional feature values were median-imputed: "
                    f"{', '.join(sorted(missing_features))}."
                )
            flash(
                message,
                "success" if skipped_topics == 0 else "warning"
            )
        else:
            message = "No predictions could be generated."
            if skipped_topics:
                message += (
                    " Complete an assessment first. Missing data: "
                    f"{', '.join(sorted(missing_features))}."
                )
            else:
                message += " No topics are available for this student."
            flash(message, "warning")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return redirect(
        url_for("student_curriculum", student_id=student_id)
        + "#learning-gap"
    )


# =====================================
# SUBJECT CURRICULUM DETAILS
# =====================================

@app.route(
    "/student/<int:student_id>/subject/<int:subject_id>/curriculum"
)
@student_required
def subject_curriculum(student_id, subject_id):

    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify subject belongs to this student
        cursor.execute("""
            SELECT
                sub.subject_id,
                sub.subject_name,
                sub.student_id,
                cs.subject_code,
                cs.credits,
                s.name
            FROM subjects sub
            JOIN students s
                ON sub.student_id = s.student_id
            LEFT JOIN curriculum_subjects cs
                ON sub.curriculum_subject_id =
                   cs.curriculum_subject_id
            WHERE sub.subject_id = ?
            AND sub.student_id = ?
        """, (subject_id, student_id))

        subject = cursor.fetchone()

        if subject is None:
            return "Subject not found for this student", 404

        # Retrieve topics and subtopics
        cursor.execute("""
            SELECT
                t.topic_id,
                t.topic_name,
                t.difficulty,
                t.curriculum_topic_id,
                ct.module_number,
                ct.estimated_duration_minutes,
                st.subtopic_id,
                st.subtopic_name,
                st.estimated_duration_minutes

            FROM topics t

            LEFT JOIN curriculum_topics ct
                ON t.curriculum_topic_id =
                   ct.curriculum_topic_id

            LEFT JOIN curriculum_subtopics st
                ON ct.curriculum_topic_id =
                   st.curriculum_topic_id

            WHERE t.subject_id = ?

            ORDER BY
                ct.module_number,
                t.topic_id,
                st.subtopic_id
        """, (subject_id,))

        rows = cursor.fetchall()

        # Group topics under modules
        modules = {}

        curriculum_topic_ids = set()

        for row in rows:

            topic_id = row[0]
            topic_name = row[1]
            difficulty = row[2]
            curriculum_topic_id = row[3]
            module_number = row[4]
            duration = row[5]
            subtopic_id = row[6]
            subtopic_name = row[7]
            subtopic_duration = row[8]

            if module_number is None:
                module_number = 0

            if curriculum_topic_id is not None:
                curriculum_topic_ids.add(curriculum_topic_id)

            if module_number not in modules:
                modules[module_number] = {}

            if topic_id not in modules[module_number]:

                modules[module_number][topic_id] = {
                    "topic_id": topic_id,
                    "topic_name": topic_name,
                    "difficulty": difficulty,
                    "duration": duration,
                    "curriculum_topic_id": curriculum_topic_id,
                    "subtopics": [],
                    "materials": []
                }

            if subtopic_id is not None:

                modules[module_number][topic_id]["subtopics"].append({
                    "subtopic_id": subtopic_id,
                    "subtopic_name": subtopic_name,
                    "duration": subtopic_duration
                })

        # Retrieve learning materials for these curriculum topics
        if curriculum_topic_ids:

            placeholders = ",".join(
                "?" for _ in curriculum_topic_ids
            )

            cursor.execute(f"""
                SELECT
                    material_id,
                    curriculum_topic_id,
                    title,
                    material_type,
                    description,
                    file_path,
                    external_url,
                    content_text
                FROM learning_materials
                WHERE curriculum_topic_id IN ({placeholders})
                ORDER BY uploaded_at DESC
            """, tuple(curriculum_topic_ids))

            materials = cursor.fetchall()

            # Attach each material to its corresponding topic
            for material in materials:

                material_data = {
                    "material_id": material[0],
                    "title": material[2],
                    "material_type": material[3],
                    "description": material[4],
                    "file_path": material[5],
                    "external_url": material[6],
                    "content_text": material[7]
                }

                curriculum_topic_id = material[1]

                for module_topics in modules.values():

                    for topic in module_topics.values():

                        if topic["curriculum_topic_id"] == curriculum_topic_id:

                            topic["materials"].append(material_data)

        return render_template(
            "subject_curriculum.html",
            student_id=student_id,
            subject=subject,
            modules=modules
        )

    finally:
        connection.close()


        # =====================================
# OPEN LEARNING MATERIAL
# =====================================

@app.route("/learning-material/<int:material_id>")
@login_required
def open_learning_material(material_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                title,
                material_type,
                file_path,
                external_url,
                content_text
            FROM learning_materials
            WHERE material_id = ?
        """, (material_id,))

        material = cursor.fetchone()

        if material is None:
            return "Learning material not found", 404

        title = material[0]
        material_type = material[1]
        file_path = material[2]
        external_url = material[3]
        content_text = material[4]

        # Open uploaded file
        if file_path:

            file_path = os.path.abspath(
                os.path.join(BASE_DIR, file_path)
            )

            upload_folder = os.path.abspath(
                app.config["UPLOAD_FOLDER"]
            )

            # Prevent access to files outside upload directory
            if os.path.commonpath(
                [upload_folder, file_path]
            ) != upload_folder:
                abort(403)

            if not os.path.isfile(file_path):
                return "Uploaded file not found", 404

            return send_file(
                file_path,
                as_attachment=False,
                download_name=os.path.basename(file_path)
            )

        # Open external resource
        if external_url:
            return redirect(external_url)

        # Display text-based material
        return render_template(
            "view_learning_material.html",
            title=title,
            material_type=material_type,
            content_text=content_text
        )

    finally:
        connection.close()
# =====================================
# SUBJECT MANAGEMENT
# =====================================

@app.route("/student/<int:student_id>/subjects", methods=["GET", "POST"])
@login_required
def manage_subjects(student_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Check whether student exists
        cursor.execute("""
            SELECT s.student_id, s.name, gp.paper_code, sgp.target_exam_year
            FROM students s
            LEFT JOIN student_gate_profiles sgp
                ON sgp.student_id = s.student_id
            LEFT JOIN gate_papers gp
                ON gp.paper_id = sgp.paper_id
            WHERE s.student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if student is None:
            return "Student not found", 404

        if not can_access_student(student_id):
            abort(403)

        message = ""

        if request.method == "POST":

            subject_name = request.form.get("subject_name", "").strip()

            if not subject_name:
                message = "Please enter a subject name."

            else:
                cursor.execute("""
                    INSERT INTO subjects (student_id, subject_name)
                    VALUES (?, ?)
                """, (student_id, subject_name))

                connection.commit()

                return redirect(
                    url_for("manage_subjects", student_id=student_id)
                )

        # Retrieve subjects belonging to this student
        cursor.execute("""
            SELECT subject_id, subject_name
            FROM subjects
            WHERE student_id = ?
            ORDER BY subject_name
        """, (student_id,))

        subjects = cursor.fetchall()

        return render_template(
            "subjects.html",
            student=student,
            subjects=subjects,
            message=message
        )

    finally:
        connection.close()

# =====================================
# LEARNING MATERIALS MANAGEMENT
# =====================================

@app.route("/students")
@admin_required
def students():
    connection = get_connection()

    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()
        cursor.execute("""
            SELECT s.student_id, s.name, s.email,
                   COALESCE(gp.paper_code, 'Not selected'),
                   sgp.target_exam_year, s.created_at
            FROM students s
            LEFT JOIN student_gate_profiles sgp
                ON sgp.student_id = s.student_id
            LEFT JOIN gate_papers gp
                ON gp.paper_id = sgp.paper_id
            ORDER BY s.student_id
        """)
        student_rows = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "students.html",
        students=student_rows,
        csrf_token=_admin_delete_csrf_token()
    )


@app.route("/admin/students/<int:student_id>/delete", methods=["POST"])
@admin_required
def admin_delete_student(student_id):
    if student_id < 1:
        abort(404)

    expected_token = session.get("admin_delete_csrf_token", "")
    submitted_token = request.form.get("csrf_token", "")
    if (
        not expected_token
        or not submitted_token
        or not secrets.compare_digest(expected_token, submitted_token)
    ):
        abort(400)
    if request.form.get("confirm_delete") != "yes":
        abort(400)

    connection = get_connection()
    deleted = False
    try:
        connection.execute("BEGIN IMMEDIATE")
        cursor = connection.cursor()
        cursor.execute(
            "SELECT student_id FROM students WHERE student_id = ?",
            (student_id,)
        )
        if cursor.fetchone() is None:
            connection.rollback()
            flash("That student no longer exists.", "error")
            return redirect(url_for("students"))

        _delete_student_records(connection, student_id)
        connection.commit()
        deleted = True
    except Exception:
        connection.rollback()
        app.logger.exception(
            "Admin student deletion failed for student ID %s.",
            student_id
        )
        flash(
            "Student could not be deleted. No changes were saved.",
            "error"
        )
    finally:
        connection.close()

    if deleted:
        flash("Student and associated personal data deleted.", "success")

    return redirect(url_for("students"))


@app.route("/admin/learning-materials", methods=["GET", "POST"])
@admin_required
def manage_learning_materials():

    connection = get_connection()
    message = ""

    try:
        cursor = connection.cursor()

        if request.method == "POST":

            title = request.form.get("title", "").strip()
            material_type = request.form.get("material_type", "").upper()
            description = request.form.get("description", "").strip()
            external_url = request.form.get("external_url", "").strip()
            content_text = request.form.get("content_text", "").strip()
            curriculum_topic_id = request.form.get("curriculum_topic_id", "")

            uploaded_file = request.files.get("material_file")
            saved_path = None

            allowed_types = [
                "PDF", "PPT", "VIDEO", "NOTES",
                "QUESTION", "PRACTICE", "REFERENCE", "OTHER"
            ]

            try:
                if not title:
                    raise ValueError("Material title is required.")

                if material_type not in allowed_types:
                    raise ValueError("Invalid material type.")

                try:
                    curriculum_topic_id = int(curriculum_topic_id)
                except (ValueError, TypeError):
                    raise ValueError("Please select a valid curriculum topic.")

                # Verify that the selected curriculum topic exists
                cursor.execute("""
                    SELECT curriculum_topic_id
                    FROM curriculum_topics
                    WHERE curriculum_topic_id = ?
                      AND curriculum_subject_id IN (
                          SELECT cs.curriculum_subject_id
                          FROM curriculum_subjects cs
                          JOIN gate_papers gp
                            ON gp.curriculum_scheme_id = cs.scheme_id
                          WHERE gp.active = 1
                      )
                      AND curriculum_subject_id IN (
                          SELECT cs.curriculum_subject_id
                          FROM curriculum_subjects cs
                          JOIN gate_papers gp
                            ON gp.curriculum_scheme_id = cs.scheme_id
                          WHERE gp.active = 1
                      )
                """, (curriculum_topic_id,))

                if cursor.fetchone() is None:
                    raise ValueError("Selected curriculum topic does not exist.")

                file_selected = (
                    uploaded_file is not None
                    and uploaded_file.filename != ""
                )

                if material_type in ["PDF", "PPT", "OTHER"] and not file_selected:
                    raise ValueError("Please select a file to upload.")

                if material_type == "VIDEO" and not external_url:
                    raise ValueError("Please enter a video URL.")

                if material_type in ["NOTES", "QUESTION", "PRACTICE", "REFERENCE"]:
                    if not content_text and not external_url and not file_selected:
                        raise ValueError("Please provide text, a link or a file.")

                # Save uploaded file if supplied
                if file_selected:

                    original_name = secure_filename(uploaded_file.filename)

                    if not original_name:
                        raise ValueError("Invalid filename.")

                    extension = original_name.rsplit(".", 1)[-1].lower()

                    if "." not in original_name or extension not in ALLOWED_EXTENSIONS:
                        raise ValueError(
                            "Unsupported file format. Allowed: PDF, PPT, PPTX, DOC, DOCX and TXT."
                        )

                    unique_filename = (
                        str(uuid.uuid4()) + "_" + original_name
                    )

                    saved_path = os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        unique_filename
                    )

                    uploaded_file.save(saved_path)

                # Store material information
                cursor.execute("""
                    INSERT INTO learning_materials (
                        curriculum_topic_id,
                        title,
                        material_type,
                        description,
                        file_path,
                        external_url,
                        content_text
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    curriculum_topic_id,
                    title,
                    material_type,
                    description,
                    saved_path,
                    external_url or None,
                    content_text or None
                ))

                connection.commit()

                message = "Learning material added successfully!"

            except ValueError as error:

                connection.rollback()

                if saved_path and os.path.exists(saved_path):
                    os.remove(saved_path)

                message = str(error)

            except Exception as error:

                connection.rollback()

                if saved_path and os.path.exists(saved_path):
                    os.remove(saved_path)

                print("Material upload error:", error)
                message = "Unable to save the material. Please try again."

        # Retrieve curriculum topics for the form
        cursor.execute("""
            SELECT
                ct.curriculum_topic_id,
                gp.paper_code,
                cs.subject_code,
                cs.subject_name,
                ct.module_number,
                ct.topic_name
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            JOIN gate_papers gp
                ON gp.curriculum_scheme_id = cs.scheme_id
               AND gp.active = 1
            ORDER BY
                gp.paper_code,
                cs.subject_code,
                ct.module_number,
                ct.curriculum_topic_id
        """)

        curriculum_topics_list = cursor.fetchall()

        # Retrieve existing learning materials
        cursor.execute("""
            SELECT
                lm.material_id,
                lm.title,
                lm.material_type,
                lm.description,
                lm.file_path,
                lm.external_url,
                lm.uploaded_at,
                ct.topic_name,
                cs.subject_name,
                cs.subject_code,
                gp.paper_code
            FROM learning_materials lm
            JOIN curriculum_topics ct
                ON lm.curriculum_topic_id =
                   ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            JOIN gate_papers gp
                ON gp.curriculum_scheme_id = cs.scheme_id
            ORDER BY lm.uploaded_at DESC, lm.material_id DESC
        """)

        materials = cursor.fetchall()

        return render_template(
            "manage_learning_materials.html",
            message=message,
            curriculum_topics=curriculum_topics_list,
            materials=materials
        )

    finally:
        connection.close()


# =====================================
# DELETE LEARNING MATERIAL
# =====================================

@app.route(
    "/admin/learning-materials/<int:material_id>/delete",
    methods=["POST"]
)
@admin_required
def delete_learning_material(material_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT file_path
            FROM learning_materials
            WHERE material_id = ?
        """, (material_id,))

        material = cursor.fetchone()

        if material is None:
            return "Learning material not found.", 404

        # Remove the uploaded file before committing the database deletion.
        if material[0]:
            file_path = os.path.abspath(material[0])
            upload_folder = os.path.abspath(
                app.config["UPLOAD_FOLDER"]
            )

            if (
                os.path.commonpath([file_path, upload_folder]) == upload_folder
                and os.path.isfile(file_path)
            ):
                try:
                    os.remove(file_path)
                except OSError as error:
                    connection.rollback()
                    print("Material file deletion error:", error)
                    flash(
                        "Unable to delete the material file. "
                        "Close any open copy and try again.",
                        "error"
                    )
                    return redirect(url_for("manage_learning_materials"))

        cursor.execute("""
            DELETE FROM learning_materials
            WHERE material_id = ?
        """, (material_id,))

        connection.commit()

        return redirect(url_for("manage_learning_materials"))

    finally:
        connection.close()

# =====================================
# PRACTICE PROBLEM MANAGEMENT
# =====================================

@app.route("/admin/practice-problems", methods=["GET", "POST"])
@admin_required
def manage_practice_problems():

    connection = get_connection()
    message = ""

    try:
        cursor = connection.cursor()

        if request.method == "POST":

            curriculum_topic_id = request.form.get(
                "curriculum_topic_id", ""
            )

            title = request.form.get("title", "").strip()
            problem_text = request.form.get("problem_text", "").strip()
            answer_type = request.form.get("answer_type", "TEXT").upper()
            expected_answer = request.form.get(
                "expected_answer", ""
            ).strip()

            solution = request.form.get("solution", "").strip()
            explanation = request.form.get("explanation", "").strip()

            try:
                curriculum_topic_id = int(curriculum_topic_id)
                difficulty = int(request.form.get("difficulty", 3))
                marks = float(request.form.get("marks", 1))
                tolerance = float(request.form.get("tolerance", 0))

                if not title or not problem_text or not expected_answer:
                    raise ValueError("Please fill in all required fields.")

                if answer_type not in ["TEXT", "NUMERIC"]:
                    raise ValueError("Invalid answer type.")

                if not 1 <= difficulty <= 5:
                    raise ValueError("Difficulty must be between 1 and 5.")

                if marks <= 0 or tolerance < 0:
                    raise ValueError("Invalid marks or tolerance.")

                if answer_type == "NUMERIC":
                    float(expected_answer)

                cursor.execute("""
                    SELECT curriculum_topic_id
                    FROM curriculum_topics
                    WHERE curriculum_topic_id = ?
                      AND curriculum_subject_id IN (
                          SELECT cs.curriculum_subject_id
                          FROM curriculum_subjects cs
                          JOIN gate_papers gp
                            ON gp.curriculum_scheme_id = cs.scheme_id
                          WHERE gp.active = 1
                      )
                """, (curriculum_topic_id,))
                if cursor.fetchone() is None:
                    raise ValueError("Select a topic from an active GATE paper.")

                cursor.execute("""
                    INSERT INTO practice_problems (
                        curriculum_topic_id,
                        title,
                        problem_text,
                        answer_type,
                        expected_answer,
                        tolerance,
                        solution,
                        explanation,
                        difficulty,
                        marks
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    curriculum_topic_id,
                    title,
                    problem_text,
                    answer_type,
                    expected_answer,
                    tolerance,
                    solution,
                    explanation,
                    difficulty,
                    marks
                ))

                connection.commit()
                message = "Practice problem added successfully!"

            except ValueError as error:
                connection.rollback()
                message = str(error)

        # Retrieve curriculum topics
        cursor.execute("""
            SELECT
                ct.curriculum_topic_id,
                gp.paper_code,
                cs.subject_code,
                cs.subject_name,
                ct.module_number,
                ct.topic_name
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            JOIN gate_papers gp
                ON gp.curriculum_scheme_id = cs.scheme_id
               AND gp.active = 1
            ORDER BY
                gp.paper_code,
                cs.subject_code,
                ct.module_number,
                ct.curriculum_topic_id
        """)

        curriculum_topics_list = cursor.fetchall()

        # Retrieve existing practice problems
        cursor.execute("""
            SELECT
                pp.problem_id,
                pp.title,
                pp.answer_type,
                pp.difficulty,
                pp.marks,
                ct.topic_name,
                cs.subject_name,
                gp.paper_code
            FROM practice_problems pp
            JOIN curriculum_topics ct
                ON pp.curriculum_topic_id =
                   ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            JOIN gate_papers gp
                ON gp.curriculum_scheme_id = cs.scheme_id
            ORDER BY pp.problem_id DESC
        """)

        problems = cursor.fetchall()

        return render_template(
            "manage_practice_problems.html",
            message=message,
            curriculum_topics=curriculum_topics_list,
            problems=problems
        )

    finally:
        connection.close() 


# =====================================
# STUDENT STUDY PREFERENCES
# =====================================

@app.route(
    "/student/<int:student_id>/study-preferences",
    methods=["GET", "POST"]
)
@login_required
def study_preferences(student_id):

    if not can_access_student(student_id):
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify student
        cursor.execute("""
            SELECT student_id, name
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            abort(404)

        message = ""

        if request.method == "POST":

            try:
                max_daily_minutes = int(
                    request.form.get("max_daily_minutes", 180)
                )

                preferred_session_minutes = int(
                    request.form.get("preferred_session_minutes", 45)
                )

                break_minutes = int(
                    request.form.get("break_minutes", 10)
                )

                reminder_enabled = int(
                    request.form.get("reminder_enabled", 1)
                )

                reminder_minutes_before = int(
                    request.form.get("reminder_minutes_before", 15)
                )

                if not 30 <= max_daily_minutes <= 720:
                    raise ValueError("Daily study time must be 30–720 minutes.")

                if not 15 <= preferred_session_minutes <= 180:
                    raise ValueError("Session duration must be 15–180 minutes.")

                if not 0 <= break_minutes <= 60:
                    raise ValueError("Break duration must be 0–60 minutes.")

                if reminder_enabled not in [0, 1]:
                    raise ValueError("Invalid reminder setting.")

                if not 0 <= reminder_minutes_before <= 120:
                    raise ValueError("Reminder time must be 0–120 minutes.")

                # Save preferences
                cursor.execute("""
                    INSERT INTO student_study_preferences (
                        student_id,
                        max_daily_minutes,
                        preferred_session_minutes,
                        break_minutes,
                        reminder_enabled,
                        reminder_minutes_before
                    )
                    VALUES (?, ?, ?, ?, ?, ?)

                    ON CONFLICT(student_id)
                    DO UPDATE SET
                        max_daily_minutes = excluded.max_daily_minutes,
                        preferred_session_minutes = excluded.preferred_session_minutes,
                        break_minutes = excluded.break_minutes,
                        reminder_enabled = excluded.reminder_enabled,
                        reminder_minutes_before = excluded.reminder_minutes_before
                """, (
                    student_id,
                    max_daily_minutes,
                    preferred_session_minutes,
                    break_minutes,
                    reminder_enabled,
                    reminder_minutes_before
                ))

                # Save weekly availability
                days = [
                    "Monday", "Tuesday", "Wednesday",
                    "Thursday", "Friday", "Saturday", "Sunday"
                ]

                availability = []

                for day in days:

                    start_time = request.form.get(
                        f"start_{day}", ""
                    ).strip()

                    end_time = request.form.get(
                        f"end_{day}", ""
                    ).strip()

                    if not start_time and not end_time:
                        continue

                    if not start_time or not end_time:
                        raise ValueError(
                            f"Please enter both times for {day}."
                        )

                    if start_time >= end_time:
                        raise ValueError(
                            f"End time must be after start time on {day}."
                        )

                    availability.append((
                        student_id,
                        day,
                        start_time,
                        end_time
                    ))

                cursor.execute("""
                    DELETE FROM student_availability
                    WHERE student_id = ?
                """, (student_id,))

                cursor.executemany("""
                    INSERT INTO student_availability (
                        student_id,
                        day_of_week,
                        start_time,
                        end_time
                    )
                    VALUES (?, ?, ?, ?)
                """, availability)

                connection.commit()

                message = "Study preferences saved successfully!"

            except ValueError as error:
                connection.rollback()
                message = str(error)

        # Retrieve saved preferences
        cursor.execute("""
            SELECT
                max_daily_minutes,
                preferred_session_minutes,
                break_minutes,
                reminder_enabled,
                reminder_minutes_before
            FROM student_study_preferences
            WHERE student_id = ?
        """, (student_id,))

        preferences = cursor.fetchone()

        if not preferences:
            preferences = (180, 45, 10, 1, 15)

        # Retrieve saved availability
        cursor.execute("""
            SELECT day_of_week, start_time, end_time
            FROM student_availability
            WHERE student_id = ?
        """, (student_id,))

        availability_rows = cursor.fetchall()

        availability = {
            row[0]: {
                "start": row[1],
                "end": row[2]
            }
            for row in availability_rows
        }

        return render_template(
            "study_preferences.html",
            student=student,
            preferences=preferences,
            availability=availability,
            message=message
        )

    finally:
        connection.close()
# =====================================
# STUDENT INTERACTIVE PRACTICE
# =====================================

@app.route(
    "/student/<int:student_id>/topic/<int:curriculum_topic_id>/practice",
    methods=["GET", "POST"]
)
@student_required
def student_practice(student_id, curriculum_topic_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify topic ownership
        cursor.execute("""
            SELECT t.topic_id, t.topic_name, s.subject_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            WHERE s.student_id = ?
              AND t.curriculum_topic_id = ?
        """, (student_id, curriculum_topic_id))

        topic = cursor.fetchone()

        if not topic:
            abort(404)

        message = ""
        result = None

        # Handle submitted answer
        if request.method == "POST":

            problem_id = request.form.get("problem_id")
            submitted_answer = request.form.get(
                "submitted_answer", ""
            ).strip()

            if not submitted_answer:
                message = "Please enter your answer."

            else:
                cursor.execute("""
                    SELECT problem_id, answer_type, expected_answer,
                           tolerance, solution, explanation, marks
                    FROM practice_problems
                    WHERE problem_id = ?
                      AND curriculum_topic_id = ?
                """, (problem_id, curriculum_topic_id))

                problem = cursor.fetchone()

                if not problem:
                    abort(404)

                is_correct = False

                if problem[1] == "NUMERIC":

                    try:
                        student_answer = float(submitted_answer)
                        correct_answer = float(problem[2])
                        tolerance = float(problem[3] or 0)

                        is_correct = (
                            abs(student_answer - correct_answer)
                            <= tolerance
                        )

                    except ValueError:
                        message = "Please enter a valid numeric answer."

                else:
                    is_correct = (
                        " ".join(submitted_answer.lower().split())
                        ==
                        " ".join(problem[2].lower().split())
                    )

                if not message:

                    marks_obtained = problem[6] if is_correct else 0

                    cursor.execute("""
                        INSERT INTO practice_attempts (
                            student_id,
                            problem_id,
                            submitted_answer,
                            is_correct,
                            marks_obtained
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        student_id,
                        problem[0],
                        submitted_answer,
                        int(is_correct),
                        marks_obtained
                    ))

                    connection.commit()

                    result = {
                        "is_correct": is_correct,
                        "expected_answer": problem[2],
                        "solution": problem[4],
                        "explanation": problem[5],
                        "marks_obtained": marks_obtained,
                        "total_marks": problem[6]
                    }

        # =====================================
        # DIFFICULTY AND PRACTICE MODE FILTERING
        # =====================================

        selected_difficulty = request.args.get(
            "difficulty", "ALL"
        )

        practice_mode = request.args.get("mode", "ALL")

        if selected_difficulty not in [
            "ALL", "EASY", "MEDIUM", "HARD"
        ]:
            selected_difficulty = "ALL"

        if practice_mode not in ["ALL", "INCORRECT"]:
            practice_mode = "ALL"

        difficulty_conditions = {
            "EASY": (1, 2),
            "MEDIUM": (3, 3),
            "HARD": (4, 5)
        }

        query = """
            SELECT
                problem_id,
                title,
                problem_text,
                answer_type,
                difficulty,
                marks
            FROM practice_problems
            WHERE curriculum_topic_id = ?
        """

        params = [curriculum_topic_id]

        # Apply difficulty filter
        if selected_difficulty != "ALL":

            minimum, maximum = difficulty_conditions[
                selected_difficulty
            ]

            query += " AND difficulty BETWEEN ? AND ?"

            params.extend([minimum, maximum])

                # Show questions whose latest attempt was incorrect
        if practice_mode == "INCORRECT":

            query += """
                AND EXISTS (
                    SELECT 1
                    FROM practice_attempts pa
                    WHERE pa.problem_id = practice_problems.problem_id
                      AND pa.student_id = ?
                      AND pa.attempt_id = (
                          SELECT MAX(pa2.attempt_id)
                          FROM practice_attempts pa2
                          WHERE pa2.problem_id = pa.problem_id
                            AND pa2.student_id = pa.student_id
                      )
                      AND pa.is_correct = 0
                )
            """

            params.append(student_id)

        # Execute query for all practice modes
        query += " ORDER BY difficulty, problem_id"

        cursor.execute(query, params)
        problems = cursor.fetchall()
        # =====================================
        # RETRIEVE PRACTICE STATISTICS
        # =====================================

        cursor.execute("""
            SELECT
                COUNT(*),
                SUM(is_correct),
                SUM(marks_obtained)
            FROM practice_attempts
            WHERE student_id = ?
              AND problem_id IN (
                  SELECT problem_id
                  FROM practice_problems
                  WHERE curriculum_topic_id = ?
              )
        """, (student_id, curriculum_topic_id))

        stats = cursor.fetchone()

        practice_stats = {
            "total_attempts": stats[0] or 0,
            "correct_attempts": stats[1] or 0,
            "marks_obtained": stats[2] or 0
        }

        return render_template(
            "practice_problems.html",
            student_id=student_id,
            topic=topic,
            problems=problems,
            result=result,
            message=message,
            practice_stats=practice_stats,
            selected_difficulty=selected_difficulty,
            practice_mode=practice_mode
        )

    finally:
        connection.close()


        # =====================================
# STUDENT PRACTICE HISTORY
# =====================================

@app.route("/student/<int:student_id>/practice-history")
@student_required
def practice_history(student_id):

    # Ensure students can access only their own practice history
    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify student
        cursor.execute("""
            SELECT student_id, name
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            abort(404)

        # Retrieve practice attempts
        cursor.execute("""
            SELECT
                pa.attempt_id,
                pp.title,
                pa.submitted_answer,
                pp.expected_answer,
                pa.is_correct,
                pa.marks_obtained,
                pp.marks,
                pa.attempt_date,
                ct.topic_name,
                cs.subject_name
            FROM practice_attempts pa
            JOIN practice_problems pp
                ON pa.problem_id = pp.problem_id
            JOIN curriculum_topics ct
                ON pp.curriculum_topic_id =
                   ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            WHERE pa.student_id = ?
            ORDER BY pa.attempt_date DESC
        """, (student_id,))

        attempts = cursor.fetchall()

        # Calculate statistics
        total_attempts = len(attempts)

        correct_attempts = sum(
            attempt[4] for attempt in attempts
        )

        total_marks = sum(
            attempt[6] for attempt in attempts
        )

        marks_obtained = sum(
            attempt[5] for attempt in attempts
        )

        accuracy = (
            (correct_attempts / total_attempts) * 100
            if total_attempts > 0 else 0
        )

        return render_template(
            "practice_history.html",
            student=student,
            attempts=attempts,
            total_attempts=total_attempts,
            correct_attempts=correct_attempts,
            marks_obtained=marks_obtained,
            total_marks=total_marks,
            accuracy=round(accuracy, 2)
        )

    finally:
        connection.close()   


# =====================================
# TOPIC-WISE PRACTICE PERFORMANCE
# =====================================

@app.route("/student/<int:student_id>/practice-analysis")
@student_required
def practice_analysis(student_id):

    # Ensure students can access only their own analysis
    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT student_id, name
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            abort(404)

        cursor.execute("""
            SELECT
                ct.curriculum_topic_id,
                ct.topic_name,
                cs.subject_name,
                COUNT(pa.attempt_id),
                SUM(CASE WHEN pa.is_correct = 1 THEN 1 ELSE 0 END),
                SUM(CASE WHEN pa.is_correct = 0 THEN 1 ELSE 0 END),
                COALESCE(SUM(pa.marks_obtained), 0)
            FROM topics t
            JOIN subjects s
                ON t.subject_id = s.subject_id
            JOIN curriculum_topics ct
                ON t.curriculum_topic_id = ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id = cs.curriculum_subject_id
            LEFT JOIN practice_problems pp
                ON ct.curriculum_topic_id = pp.curriculum_topic_id
            LEFT JOIN practice_attempts pa
                ON pp.problem_id = pa.problem_id
                AND pa.student_id = ?
            WHERE s.student_id = ?
            GROUP BY ct.curriculum_topic_id
            ORDER BY cs.subject_name, ct.topic_name
        """, (student_id, student_id))

        rows = cursor.fetchall()

        topics = []

        for row in rows:

            total = row[3] or 0
            correct = row[4] or 0
            incorrect = row[5] or 0

            accuracy = (
                (correct / total) * 100
                if total > 0 else 0
            )

            if total == 0:
                level = "Not Attempted"
            elif accuracy >= 75:
                level = "Strong"
            elif accuracy >= 50:
                level = "Average"
            else:
                level = "Needs Improvement"

            topics.append({
                "topic_id": row[0],
                "topic_name": row[1],
                "subject_name": row[2],
                "total_attempts": total,
                "correct": correct,
                "incorrect": incorrect,
                "marks": row[6],
                "accuracy": round(accuracy, 2),
                "level": level
            })

        return render_template(
            "practice_analysis.html",
            student=student,
            topics=topics
        )

    finally:
        connection.close() 
# =====================================
# TOPIC MANAGEMENT
# =====================================

@app.route("/subject/<int:subject_id>/topics", methods=["GET", "POST"])
@login_required
def manage_topics(subject_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Get subject and student information
        cursor.execute("""
            SELECT subjects.subject_id,
                   subjects.subject_name,
                   students.student_id,
                   students.name
            FROM subjects
            JOIN students
            ON subjects.student_id = students.student_id
            WHERE subjects.subject_id = ?
        """, (subject_id,))

        subject = cursor.fetchone()

        if subject is None:
            return "Subject not found", 404

        if not can_access_student(subject[2]):
            abort(403)

        message = ""

        if request.method == "POST":

            topic_name = request.form.get("topic_name", "").strip()

            try:
                difficulty = int(request.form.get("difficulty", ""))

                if not topic_name:
                    raise ValueError("Enter a topic name.")

                if not 1 <= difficulty <= 5:
                    raise ValueError("Difficulty must be between 1 and 5.")

                cursor.execute("""
                    INSERT INTO topics
                    (subject_id, topic_name, difficulty)
                    VALUES (?, ?, ?)
                """, (subject_id, topic_name, difficulty))

                connection.commit()

                return redirect(
                    url_for("manage_topics", subject_id=subject_id)
                )

            except ValueError as e:
                message = str(e)

        # Retrieve topics
        cursor.execute("""
            SELECT topic_id, topic_name, difficulty
            FROM topics
            WHERE subject_id = ?
            ORDER BY topic_name
        """, (subject_id,))

        topics_list = cursor.fetchall()

        return render_template(
            "topics.html",
            subject=subject,
            topics=topics_list,
            message=message
        )

    finally:
        connection.close()

        # =====================================
# TOPIC ASSESSMENT
# =====================================

@app.route("/topic/<int:topic_id>/assessment", methods=["GET", "POST"])
@login_required
def manage_assessments(topic_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Get topic, subject and student details
        cursor.execute("""
            SELECT
                t.topic_id,
                t.topic_name,
                t.difficulty,
                s.subject_name,
                st.student_id,
                st.name,
                s.subject_id
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN students st ON s.student_id = st.student_id
            WHERE t.topic_id = ?
        """, (topic_id,))

        topic = cursor.fetchone()

        if topic is None:
            return "Topic not found", 404

        if not can_access_student(topic[4]):
            abort(403)

        message = ""
        message_type = ""

        if request.method == "POST":

            try:
                score = float(request.form["score"])
                total_marks = float(request.form["total_marks"])
                response_time = float(request.form["response_time"])

                if total_marks <= 0:
                    raise ValueError("Total marks must be positive.")

                if score < 0 or score > total_marks:
                    raise ValueError(
                        "Obtained marks must be between 0 and total marks."
                    )

                if response_time <= 0:
                    raise ValueError(
                        "Response time must be greater than zero."
                    )

                cursor.execute("""
                    INSERT INTO assessments
                    (student_id, topic_id, score, total_marks, response_time)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    topic[4],
                    topic_id,
                    score,
                    total_marks,
                    response_time
                ))

                connection.commit()

                return redirect(
                    url_for("manage_assessments", topic_id=topic_id)
                )

            except ValueError as e:
                message = str(e)
                message_type = "error"

        # Retrieve previous assessment attempts
        cursor.execute("""
            SELECT
                score,
                total_marks,
                response_time,
                assessment_date
            FROM assessments
            WHERE student_id = ? AND topic_id = ?
            ORDER BY assessment_date DESC, assessment_id DESC
        """, (topic[4], topic_id))

        attempts = cursor.fetchall()

        return render_template(
            "assessment.html",
            topic=topic,
            attempts=attempts,
            message=message,
            message_type=message_type
        )

    finally:
        connection.close()

        # =====================================
# STUDY SESSION MANAGEMENT
# =====================================

@app.route("/topic/<int:topic_id>/sessions", methods=["GET", "POST"])
@login_required
def manage_sessions(topic_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Retrieve topic, subject and student information
        cursor.execute("""
            SELECT
                t.topic_id,
                t.topic_name,
                s.subject_name,
                st.student_id,
                st.name,
                s.subject_id
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN students st ON s.student_id = st.student_id
            WHERE t.topic_id = ?
        """, (topic_id,))

        topic = cursor.fetchone()

        if topic is None:
            return "Topic not found", 404

        if not can_access_student(topic[3]):
            abort(403)

        message = ""

        if request.method == "POST":

            try:
                scheduled_date = request.form.get("scheduled_date")
                duration = int(request.form.get("duration_minutes", ""))

                datetime.strptime(scheduled_date, "%Y-%m-%d")

                if not 1 <= duration <= 1440:
                    raise ValueError("Duration must be between 1 and 1440 minutes.")

                cursor.execute("""
                    INSERT INTO study_sessions
                    (student_id, topic_id, scheduled_date, duration_minutes)
                    VALUES (?, ?, ?, ?)
                """, (
                    topic[3],
                    topic_id,
                    scheduled_date,
                    duration
                ))

                connection.commit()

                return redirect(
                    url_for("manage_sessions", topic_id=topic_id)
                )

            except (ValueError, TypeError):
                message = "Please enter a valid date and duration."

        # Retrieve all sessions for this topic
        cursor.execute("""
            SELECT
                session_id,
                scheduled_date,
                duration_minutes,
                status
            FROM study_sessions
            WHERE student_id = ? AND topic_id = ?
            ORDER BY scheduled_date DESC, session_id DESC
        """, (topic[3], topic_id))

        sessions = cursor.fetchall()


        # Calculate completion statistics
        total_sessions = len(sessions)

        completed_sessions = sum(
            1 for session in sessions
            if session[3].lower() == "completed"
        )

        completion_rate = (
            completed_sessions / total_sessions
            if total_sessions > 0 else 0
        )

        return render_template(
            "sessions.html",
            topic=topic,
            sessions=sessions,
            message=message,
            total_sessions=total_sessions,
            completed_sessions=completed_sessions,
            completion_rate=round(completion_rate * 100, 2)
        )

    finally:
        connection.close()


# =====================================
# UPDATE STUDY SESSION STATUS
# =====================================

@app.route("/study-session/<int:session_id>/status", methods=["POST"])
@login_required
def update_session_status(session_id):

    status = request.form.get("status", "").strip().title()

    allowed_statuses = [
        "Pending",
        "Completed",
        "Skipped",
        "Postponed"
    ]

    if status not in allowed_statuses:
        return "Invalid session status", 400

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT student_id, topic_id
            FROM study_sessions
            WHERE session_id = ?
        """, (session_id,))
        session_owner = cursor.fetchone()

        if session_owner is None:
            return "Study session not found", 404

        if not can_access_student(session_owner[0]):
            abort(403)

        cursor.execute("""
            UPDATE study_sessions
            SET status = ?
            WHERE session_id = ?
        """, (status, session_id))

        connection.commit()

        if cursor.rowcount == 0:
            return "Study session not found", 404

        cursor.execute("""
            SELECT topic_id
            FROM study_sessions
            WHERE session_id = ?
        """, (session_id,))

        result = cursor.fetchone()

        return redirect(
            url_for("manage_sessions", topic_id=result[0])
        )

    finally:
        connection.close()

        # =====================================
# QUIZ QUESTION MANAGEMENT
# =====================================

@app.route("/topic/<int:topic_id>/questions", methods=["GET", "POST"])
@admin_required
def manage_questions(topic_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Retrieve topic and subject details
        cursor.execute("""
            SELECT
                t.topic_id,
                t.topic_name,
                s.subject_name,
                st.name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN students st ON s.student_id = st.student_id
            WHERE t.topic_id = ?
        """, (topic_id,))

        topic = cursor.fetchone()

        if topic is None:
            return "Topic not found", 404

        message = ""

        if request.method == "POST":

            question = request.form.get(
                "question_text", ""
            ).strip()

            option_a = request.form.get("option_a", "").strip()
            option_b = request.form.get("option_b", "").strip()
            option_c = request.form.get("option_c", "").strip()
            option_d = request.form.get("option_d", "").strip()

            correct_option = request.form.get(
                "correct_option", ""
            ).strip().upper()

            explanation = request.form.get(
                "explanation", ""
            ).strip()

            options = [
                option_a,
                option_b,
                option_c,
                option_d
            ]

            if not question or any(not option for option in options):
                message = "Please fill in the question and all four options."

            elif correct_option not in ["A", "B", "C", "D"]:
                message = "Please select a valid correct answer."

            else:

                cursor.execute("""
                    INSERT INTO quiz_questions (
                        topic_id,
                        question_text,
                        option_a,
                        option_b,
                        option_c,
                        option_d,
                        correct_option,
                        explanation
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    topic_id,
                    question,
                    option_a,
                    option_b,
                    option_c,
                    option_d,
                    correct_option,
                    explanation
                ))

                connection.commit()

                return redirect(
                    url_for(
                        "manage_questions",
                        topic_id=topic_id
                    )
                )

        # Retrieve questions for this topic
        cursor.execute("""
            SELECT
                question_id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_option,
                explanation
            FROM quiz_questions
            WHERE topic_id = ?
            ORDER BY question_id DESC
        """, (topic_id,))

        questions = cursor.fetchall()

        return render_template(
            "manage_questions.html",
            topic=topic,
            questions=questions,
            message=message
        )

    finally:
        connection.close()

        # =====================================
# STUDENT QUIZ SYSTEM
# =====================================

@app.route(
    "/student/<int:student_id>/topic/<int:topic_id>/quiz",
    methods=["GET", "POST"]
)
@student_required
def take_quiz(student_id, topic_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify that the topic belongs to this student
        cursor.execute("""
            SELECT
                t.topic_id,
                t.topic_name,
                s.subject_name,
                st.name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            JOIN students st ON s.student_id = st.student_id
            WHERE t.topic_id = ?
            AND st.student_id = ?
        """, (topic_id, student_id))

        topic = cursor.fetchone()

        if topic is None:
            return "Student or topic not found", 404

        # Retrieve questions WITHOUT correct answers
        cursor.execute("""
            SELECT
                question_id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d
            FROM quiz_questions
            WHERE topic_id = ?
            ORDER BY question_id
        """, (topic_id,))

        questions = cursor.fetchall()

        if not questions:
            return "No questions available for this topic.", 404

        quiz_started_key = "quiz_started_{}_{}".format(student_id, topic_id)
        if request.method == "GET":
            session[quiz_started_key] = time.time()

        if request.method == "POST":

            # Get submitted answers
            answers = {}

            for question in questions:

                question_id = question[0]

                selected = request.form.get(
                    f"question_{question_id}", ""
                ).strip().upper()

                if selected not in ["A", "B", "C", "D"]:
                    return render_template(
                        "take_quiz.html",
                        topic=topic,
                        questions=questions,
                        error="Please answer every question."
                    )

                answers[question_id] = selected

            # Retrieve correct answers
            cursor.execute("""
                SELECT question_id, correct_option, explanation
                FROM quiz_questions
                WHERE topic_id = ?
            """, (topic_id,))

            correct_answers = {
                row[0]: {
                    "answer": row[1],
                    "explanation": row[2]
                }
                for row in cursor.fetchall()
            }

            # Calculate score
            correct_count = sum(
                1 for question_id, selected in answers.items()
                if selected == correct_answers[question_id]["answer"]
            )

            total_questions = len(questions)

            accuracy = correct_count / total_questions
            started_at = session.pop(quiz_started_key, None)
            response_time = None
            if isinstance(started_at, (int, float)):
                elapsed_seconds = time.time() - started_at
                if 0 <= elapsed_seconds <= 3600:
                    response_time = elapsed_seconds / total_questions

            # Save quiz attempt
            cursor.execute("""
                INSERT INTO quiz_attempts (
                    student_id,
                    topic_id,
                    total_questions,
                    correct_answers,
                    accuracy
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                student_id,
                topic_id,
                total_questions,
                correct_count,
                accuracy
            ))

            attempt_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO assessments (
                    student_id, topic_id, score, total_marks, response_time
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                student_id,
                topic_id,
                correct_count,
                total_questions,
                response_time
            ))

            # Save individual responses
            for question_id, selected in answers.items():

                is_correct = int(
                    selected == correct_answers[question_id]["answer"]
                )

                cursor.execute("""
                    INSERT INTO quiz_responses (
                        quiz_attempt_id,
                        question_id,
                        selected_option,
                        is_correct
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    attempt_id,
                    question_id,
                    selected,
                    is_correct
                ))

            # Save quiz before attempting ML prediction
            connection.commit()

            # =====================================
            # AUTOMATIC ML PREDICTION
            # =====================================

            try:

                features, missing = extract_features(
                    connection=connection,
                    student_id=student_id,
                    topic_id=topic_id
                )

                if features is not None:

                    risk = model.predict_proba(features)[0][1]

                    difficulty = features["topic_difficulty"].iloc[0]
                    days_to_exam = features["days_to_exam"].iloc[0]

                    priority = calculate_priority(
                        risk,
                        difficulty,
                        days_to_exam
                    )

                    level = get_priority_level(priority)

                    cursor.execute("""
                        INSERT INTO predictions (
                            student_id,
                            topic_id,
                            risk_probability,
                            priority_score,
                            priority_level,
                            model_name
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        student_id,
                        topic_id,
                        float(risk),
                        float(priority),
                        level,
                        "Logistic Regression"
                    ))

                    connection.commit()

            except Exception as prediction_error:
                connection.rollback()
                print("Automatic prediction failed:", prediction_error)

            # Redirect to result page
            return redirect(
                url_for(
                    "quiz_result",
                    attempt_id=attempt_id
                )
            )

        return render_template(
            "take_quiz.html",
            topic=topic,
            questions=questions,
            error=None
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# =====================================
# QUIZ RESULT
# =====================================

@app.route("/quiz-result/<int:attempt_id>")
@student_required
def quiz_result(attempt_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                qa.quiz_attempt_id,
                qa.student_id,
                qa.total_questions,
                qa.correct_answers,
                qa.accuracy,
                qa.attempt_date,
                t.topic_name
            FROM quiz_attempts qa
            JOIN topics t ON qa.topic_id = t.topic_id
            WHERE qa.quiz_attempt_id = ?
        """, (attempt_id,))

        result = cursor.fetchone()

        if result is None:
            return "Quiz result not found", 404

        if session.get("student_id") != result[1]:
            abort(403)

        cursor.execute("""
            SELECT
                q.question_text,
                qr.selected_option,
                q.correct_option,
                qr.is_correct,
                q.explanation
            FROM quiz_responses qr
            JOIN quiz_questions q
                ON qr.question_id = q.question_id
            WHERE qr.quiz_attempt_id = ?
        """, (attempt_id,))

        responses = cursor.fetchall()

        return render_template(
            "quiz_result.html",
            result=result,
            responses=responses
        )

    finally:
        connection.close()

        # =====================================
# DATABASE-DRIVEN ML PREDICTION
# =====================================

@app.route("/student/<int:student_id>/topic/<int:topic_id>/analysis")
@student_required
def learning_analysis(student_id, topic_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT s.student_id, t.topic_name, s.subject_name
            FROM topics t
            JOIN subjects s ON t.subject_id = s.subject_id
            WHERE t.topic_id = ?
        """, (topic_id,))
        topic_owner = cursor.fetchone()

        if topic_owner is None:
            return "Topic not found", 404

        if topic_owner[0] != student_id:
            abort(403)

        # Extract actual student learning features
        features, missing = extract_features(
            connection=connection,
            student_id=student_id,
            topic_id=topic_id
        )

        # Check whether all required features are available
        if features is None:
            return render_template(
                "learning_analysis.html",
                student_id=student_id,
                topic_name=topic_owner[1],
                subject_name=topic_owner[2],
                missing=missing
            ), 400

        # Predict learning risk
        prediction = model.predict(features)[0]

        risk = model.predict_proba(features)[0][1]

        # Get difficulty and exam urgency
        difficulty = features["topic_difficulty"].iloc[0]
        days_to_exam = features["days_to_exam"].iloc[0]

        # Calculate topic priority
        priority = calculate_priority(
            risk,
            difficulty,
            days_to_exam
        )

        level = get_priority_level(priority)

        connection.execute("""
            INSERT INTO predictions (
                student_id,
                topic_id,
                risk_probability,
                priority_score,
                priority_level,
                model_name,
                prediction_date
            )
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            student_id,
            topic_id,
            float(risk),
            float(priority),
            level,
            "Logistic Regression"
        ))

        connection.commit()
        return render_template(
            "learning_analysis.html",
            student_id=student_id,
            topic_name=topic_owner[1],
            subject_name=topic_owner[2],
            prediction=prediction,
            imputed_features=missing,
            risk_percentage=round(risk * 100, 2),
            priority_score=round(priority, 4),
            priority_level=level,
            missing=[]
        )

    finally:
        connection.close()

# =====================================
# STUDENT PREDICTION HISTORY
# =====================================

@app.route("/student/<int:student_id>/predictions")
@student_required
def prediction_history(student_id):

    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                p.prediction_id,
                s.name,
                t.topic_name,
                p.risk_probability,
                p.priority_score,
                p.priority_level,
                p.model_name,
                p.prediction_date
            FROM predictions p
            JOIN students s
                ON p.student_id = s.student_id
            JOIN topics t
                ON p.topic_id = t.topic_id
            WHERE p.student_id = ?
            ORDER BY p.prediction_date DESC
        """, (student_id,))

        predictions = cursor.fetchall()

        return render_template(
            "prediction_history.html",
            predictions=predictions,
            student_id=student_id
        )

    finally:
        connection.close()

# ==========================================
# STUDENT WEEKLY TIMETABLE
# ==========================================

@app.route("/student/<int:student_id>/timetable")
@student_required
def student_timetable(student_id):

    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT student_id, name
        FROM students
        WHERE student_id = ?
    """, (student_id,))

    student = cursor.fetchone()

    if not student:
        connection.close()
        return "Student not found", 404

    today = date.today()
    last_day = today + timedelta(days=6)

    cursor.execute("""
        SELECT
            ss.session_id,
            ss.scheduled_date,
            ss.start_time,
            ss.end_time,
            ss.duration_minutes,
            ss.status,
            t.topic_name,
            s.subject_name
        FROM study_sessions ss
        JOIN topics t ON ss.topic_id = t.topic_id
        JOIN subjects s ON t.subject_id = s.subject_id
        WHERE ss.student_id = ?
          AND ss.scheduled_date BETWEEN ? AND ?
        ORDER BY ss.scheduled_date, ss.start_time
    """, (student_id, today, last_day))

    sessions = cursor.fetchall()
        # Get student reminder preferences
    cursor.execute("""
        SELECT reminder_enabled, reminder_minutes_before
        FROM student_study_preferences
        WHERE student_id = ?
    """, (student_id,))

    reminder_settings = cursor.fetchone()

    if reminder_settings:
        reminder_enabled = reminder_settings[0]
        reminder_minutes_before = reminder_settings[1]
    else:
        reminder_enabled = 1
        reminder_minutes_before = 15
    # Get student engagement analysis
    engagement = analyze_engagement(student_id)
    total_sessions = len(sessions)

    completed_sessions = sum(
        1 for session in sessions
        if session[5] and session[5].lower() == "completed"
    )

    pending_sessions = sum(
        1 for session in sessions
        if session[5] and session[5].lower() in ("pending", "in progress")
    )

    weekly_progress = (
        (completed_sessions / total_sessions) * 100
        if total_sessions > 0 else 0
    )

    connection.close()

    return render_template(
        "student_timetable.html",
        student=student,
        sessions=sessions,
        today=today,
        last_day=last_day,
        total_sessions=total_sessions,
        completed_sessions=completed_sessions,
        pending_sessions=pending_sessions,
        weekly_progress=weekly_progress,
        engagement=engagement,
        reminder_enabled=reminder_enabled,
        reminder_minutes_before=reminder_minutes_before
    )

# ==========================================
# COMPLETE STUDY SESSION
# ==========================================

@app.route(
    "/student/<int:student_id>/session/<int:session_id>/complete",
    methods=["POST"]
)
@student_required
def complete_study_session(student_id, session_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE study_sessions
        SET status = 'Completed',
            completed_at = CURRENT_TIMESTAMP
        WHERE session_id = ?
          AND student_id = ?
          AND status IN ('Pending', 'In Progress')
    """, (session_id, student_id))

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated:
        flash("Study session completed successfully!", "success")
    else:
        flash("Session could not be completed.", "error")

    return redirect(
        url_for("student_timetable", student_id=student_id)
    )
# ==========================================
# SKIP STUDY SESSION
# ==========================================

@app.route(
    "/student/<int:student_id>/session/<int:session_id>/skip",
    methods=["POST"]
)
@student_required
def skip_study_session(student_id, session_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        UPDATE study_sessions
        SET status = 'Skipped'
        WHERE session_id = ?
          AND student_id = ?
          AND status IN ('Pending', 'In Progress')
    """, (session_id, student_id))

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated:
        flash("Study session marked as skipped.", "success")
    else:
        flash("Session could not be skipped.", "error")

    return redirect(
        url_for("student_timetable", student_id=student_id)
    )

# ==========================================
# RESCHEDULE STUDY SESSION
# ==========================================

@app.route(
    "/student/<int:student_id>/session/<int:session_id>/reschedule",
    methods=["POST"]
)
@student_required
def reschedule_study_session(student_id, session_id):

    if session.get("student_id") != student_id:
        abort(403)

    success, message = reschedule_session(
        student_id,
        session_id
    )

    if success:
        flash(message, "success")
    else:
        flash(message, "error")

    return redirect(
        url_for("student_timetable", student_id=student_id)
    )

# ==========================================
# AUTOMATIC MISSED SESSION RESCHEDULING
# ==========================================

@app.route(
    "/student/<int:student_id>/auto-reschedule",
    methods=["POST"]
)
@student_required
def automatic_reschedule(student_id):

    if session.get("student_id") != student_id:
        abort(403)

    # Step 1: Detect missed sessions
    missed_count = detect_missed_sessions(student_id)

    # Step 2: Reschedule missed sessions
    result = auto_reschedule_missed_sessions(student_id)

    message = (
        f"Newly detected missed sessions: {missed_count}. "
        f"Missed or skipped sessions rescheduled: {result['rescheduled']}. "
        f"Could not reschedule: {result['failed']}."
    )

    flash(message, "success" if result["failed"] == 0 else "error")

    return redirect(
        url_for("student_timetable", student_id=student_id)
    )

# ==========================================
# UPDATE STUDY REMINDER PREFERENCES
# ==========================================

@app.route("/student/<int:student_id>/update-reminders", methods=["POST"])
@student_required
def update_reminders(student_id):

    if session.get("student_id") != student_id:
        abort(403)

    reminder_enabled = 1 if request.form.get("reminder_enabled") == "1" else 0

    try:
        reminder_minutes_before = int(
            request.form.get("reminder_minutes_before", 15)
        )
    except ValueError:
        return "Invalid reminder time", 400

    if reminder_minutes_before not in (5, 10, 15, 30):
        return "Invalid reminder interval", 400

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO student_study_preferences (
            student_id,
            reminder_enabled,
            reminder_minutes_before
        )
        VALUES (?, ?, ?)
        ON CONFLICT(student_id)
        DO UPDATE SET
            reminder_enabled = excluded.reminder_enabled,
            reminder_minutes_before = excluded.reminder_minutes_before
    """, (
        student_id,
        reminder_enabled,
        reminder_minutes_before
    ))

    connection.commit()
    connection.close()

    flash("Reminder preferences updated successfully!", "success")

    return redirect(url_for(
        "student_timetable",
        student_id=student_id
    ))

# ==========================================
# STUDENT RESCHEDULING HISTORY
# ==========================================

@app.route("/student/<int:student_id>/rescheduling-history")
@student_required
def rescheduling_history(student_id):

    if session.get("student_id") != student_id:
        abort(403)

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Verify student
        cursor.execute("""
            SELECT student_id, name
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if not student:
            return "Student not found", 404

        # Retrieve rescheduling history
        cursor.execute("""
            SELECT
                rh.history_id,
                rh.session_id,
                cs.subject_name,
                ct.topic_name,
                rh.original_date,
                rh.original_start_time,
                rh.original_end_time,
                rh.new_date,
                rh.new_start_time,
                rh.new_end_time,
                rh.reason,
                rh.rescheduled_at
            FROM rescheduling_history rh

            JOIN study_sessions ss
                ON rh.session_id = ss.session_id

            JOIN topics t
                ON ss.topic_id = t.topic_id

            JOIN subjects s
                ON t.subject_id = s.subject_id

            LEFT JOIN curriculum_topics ct
                ON t.curriculum_topic_id = ct.curriculum_topic_id

            LEFT JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id = cs.curriculum_subject_id

            WHERE rh.student_id = ?

            ORDER BY rh.rescheduled_at DESC, rh.history_id DESC
        """, (student_id,))

        history = cursor.fetchall()

        # Calculate statistics
        total_rescheduled = len(history)

        missed_rescheduled = sum(
            1 for item in history if item[10] == "Missed"
        )

        skipped_rescheduled = sum(
            1 for item in history if item[10] == "Skipped"
        )

        return render_template(
            "rescheduling_history.html",
            student=student,
            history=history,
            total_rescheduled=total_rescheduled,
            missed_rescheduled=missed_rescheduled,
            skipped_rescheduled=skipped_rescheduled
        )

    finally:
        connection.close()


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():

    connection = get_connection()

    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()

        # Total students
        cursor.execute("SELECT COUNT(*) FROM students")
        total_students = cursor.fetchone()[0]

        # Total subjects
        cursor.execute("SELECT COUNT(*) FROM subjects")
        total_subjects = cursor.fetchone()[0]

        # Total topics
        cursor.execute("SELECT COUNT(*) FROM topics")
        total_topics = cursor.fetchone()[0]

        # Total learning materials
        cursor.execute("SELECT COUNT(*) FROM learning_materials")
        total_materials = cursor.fetchone()[0]

        # Recent registered students
        cursor.execute("""
            SELECT s.student_id, s.name, s.email,
                   COALESCE(gp.paper_code, 'Not selected'),
                   sgp.target_exam_year
            FROM students s
            LEFT JOIN student_gate_profiles sgp
                ON sgp.student_id = s.student_id
            LEFT JOIN gate_papers gp
                ON gp.paper_id = sgp.paper_id
            ORDER BY s.student_id DESC
            LIMIT 5
        """)

        recent_students = cursor.fetchall()

    finally:
        connection.close()

    return render_template(
        "admin_dashboard.html",
        admin_name=session.get("admin_name"),
        total_students=total_students,
        total_subjects=total_subjects,
        total_topics=total_topics,
        total_materials=total_materials,
        recent_students=recent_students
    )


@app.route("/admin/gate-curriculum", methods=["GET", "POST"])
@admin_required
def manage_gate_curriculum():
    connection = get_connection()
    message = ""
    try:
        initialize_gate_curriculum(connection)
        cursor = connection.cursor()
        if request.method == "POST":
            action = request.form.get("action", "")
            try:
                if action == "add_paper":
                    code = request.form.get("paper_code", "").strip().upper()
                    name = request.form.get("paper_name", "").strip()
                    if not (2 <= len(code) <= 4 and code.isalnum()):
                        raise ValueError("Paper code must be 2–4 letters or digits.")
                    if not name or len(name) > 120:
                        raise ValueError("Enter a paper name up to 120 characters.")
                    scheme_name = "GATE {} - {}".format(code, name)
                    cursor.execute("""
                        INSERT INTO curriculum_schemes (scheme_name, description)
                        VALUES (?, ?)
                    """, (scheme_name, "GATE paper " + code))
                    scheme_id = cursor.lastrowid
                    cursor.execute("""
                        INSERT INTO gate_papers
                            (paper_code, paper_name, curriculum_scheme_id)
                        VALUES (?, ?, ?)
                    """, (code, name, scheme_id))
                    message = "GATE paper added."
                elif action == "add_subject":
                    paper_id = int(request.form.get("paper_id", ""))
                    code = request.form.get("subject_code", "").strip().upper()
                    name = request.form.get("subject_name", "").strip()
                    cursor.execute("""
                        SELECT curriculum_scheme_id FROM gate_papers
                        WHERE paper_id = ? AND active = 1
                    """, (paper_id,))
                    paper = cursor.fetchone()
                    if not paper:
                        raise ValueError("Choose an active GATE paper.")
                    if not code or len(code) > 20 or not name or len(name) > 120:
                        raise ValueError("Enter a valid subject code and name.")
                    cursor.execute("""
                        SELECT department_id FROM departments
                        WHERE department_code = 'GATE'
                    """)
                    department_id = cursor.fetchone()[0]
                    cursor.execute("""
                        INSERT INTO curriculum_subjects (
                            scheme_id, department_id, semester, subject_code,
                            subject_name, course_category, is_elective
                        )
                        VALUES (?, ?, 1, ?, ?, 'GATE Core', 0)
                    """, (paper[0], department_id, code, name))
                    curriculum_subject_id = cursor.lastrowid
                    cursor.execute(
                        "UPDATE gate_papers SET curriculum_ready = 1 WHERE paper_id = ?",
                        (paper_id,)
                    )
                    _sync_gate_subject(connection, curriculum_subject_id)
                    message = "Subject added to the selected GATE paper."
                elif action == "update_subject":
                    subject_id = int(request.form.get("subject_id", ""))
                    code = request.form.get("subject_code", "").strip().upper()
                    name = request.form.get("subject_name", "").strip()
                    if not code or len(code) > 20 or not name or len(name) > 120:
                        raise ValueError("Enter a valid subject code and name.")
                    cursor.execute("""
                        UPDATE curriculum_subjects
                        SET subject_code = ?, subject_name = ?
                        WHERE curriculum_subject_id = ?
                          AND scheme_id IN (
                              SELECT curriculum_scheme_id
                              FROM gate_papers
                          )
                    """, (code, name, subject_id))
                    if cursor.rowcount != 1:
                        raise ValueError("GATE subject was not found.")
                    _sync_gate_subject(connection, subject_id)
                    message = "GATE subject updated."
                elif action == "add_topic":
                    subject_id = int(request.form.get("subject_id", ""))
                    name = request.form.get("topic_name", "").strip()
                    difficulty = int(request.form.get("difficulty", ""))
                    try:
                        duration = int(request.form.get("duration_minutes", "60"))
                    except ValueError:
                        raise ValueError("Study duration must be a whole number.")
                    if not name or len(name) > 160:
                        raise ValueError("Enter a valid topic name.")
                    if difficulty not in range(1, 6) or duration not in range(15, 481):
                        raise ValueError("Use difficulty 1–5 and duration 15–480 minutes.")
                    cursor.execute("""
                        SELECT cs.curriculum_subject_id
                        FROM curriculum_subjects cs
                        JOIN gate_papers gp ON gp.curriculum_scheme_id = cs.scheme_id
                        WHERE cs.curriculum_subject_id = ? AND gp.active = 1
                    """, (subject_id,))
                    if cursor.fetchone() is None:
                        raise ValueError("Choose a subject from an active GATE paper.")
                    cursor.execute("""
                        SELECT COALESCE(MAX(module_number), 0) + 1
                        FROM curriculum_topics WHERE curriculum_subject_id = ?
                    """, (subject_id,))
                    module_number = cursor.fetchone()[0]
                    cursor.execute("""
                        INSERT INTO curriculum_topics (
                            curriculum_subject_id, module_number, topic_name,
                            difficulty, estimated_duration_minutes
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (subject_id, module_number, name, difficulty, duration))
                    topic_id = cursor.lastrowid
                    subtopics = [
                        value.strip()
                        for value in request.form.get("subtopics", "").splitlines()
                        if value.strip()
                    ]
                    if not subtopics:
                        raise ValueError("Add at least one subtopic, one per line.")
                    cursor.executemany("""
                        INSERT INTO curriculum_subtopics (
                            curriculum_topic_id, subtopic_name, difficulty,
                            estimated_duration_minutes
                        )
                        VALUES (?, ?, ?, 30)
                    """, [(topic_id, value, difficulty) for value in subtopics])
                    _sync_gate_subject(connection, subject_id)
                    message = "Topic and subtopics added."
                elif action == "update_difficulty":
                    topic_id = int(request.form.get("topic_id", ""))
                    difficulty = int(request.form.get("difficulty", ""))
                    if difficulty not in range(1, 6):
                        raise ValueError("Difficulty must be from 1 to 5.")
                    cursor.execute("""
                        UPDATE curriculum_topics
                        SET difficulty = ?
                        WHERE curriculum_topic_id = ?
                          AND curriculum_subject_id IN (
                              SELECT cs.curriculum_subject_id
                              FROM curriculum_subjects cs
                              JOIN gate_papers gp
                                ON gp.curriculum_scheme_id = cs.scheme_id
                          )
                    """, (difficulty, topic_id))
                    if cursor.rowcount != 1:
                        raise ValueError("GATE topic was not found.")
                    cursor.execute(
                        "SELECT curriculum_subject_id FROM curriculum_topics "
                        "WHERE curriculum_topic_id = ?",
                        (topic_id,)
                    )
                    _sync_gate_subject(connection, cursor.fetchone()[0])
                    message = "Topic difficulty updated."
                else:
                    raise ValueError("Unknown curriculum action.")
                connection.commit()
            except ValueError as error:
                connection.rollback()
                message = str(error)
            except sqlite3.IntegrityError:
                connection.rollback()
                message = "That paper, subject code, or entry already exists."

        cursor.execute("""
            SELECT paper_id, paper_code, paper_name, curriculum_ready, active
            FROM gate_papers ORDER BY paper_code
        """)
        papers = cursor.fetchall()
        cursor.execute("""
            SELECT cs.curriculum_subject_id, gp.paper_code, gp.paper_name,
                   cs.subject_code, cs.subject_name,
                   COUNT(DISTINCT ct.curriculum_topic_id)
            FROM curriculum_subjects cs
            JOIN gate_papers gp ON gp.curriculum_scheme_id = cs.scheme_id
            LEFT JOIN curriculum_topics ct
                ON ct.curriculum_subject_id = cs.curriculum_subject_id
            GROUP BY cs.curriculum_subject_id, gp.paper_code, gp.paper_name,
                     cs.subject_code, cs.subject_name
            ORDER BY gp.paper_code, cs.subject_name
        """)
        subjects = cursor.fetchall()
        cursor.execute("""
            SELECT ct.curriculum_topic_id, gp.paper_code, cs.subject_name,
                   ct.topic_name, ct.difficulty
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
                ON cs.curriculum_subject_id = ct.curriculum_subject_id
            JOIN gate_papers gp ON gp.curriculum_scheme_id = cs.scheme_id
            ORDER BY gp.paper_code, cs.subject_name, ct.topic_name
        """)
        topics = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "admin_gate_curriculum.html",
        message=message,
        papers=papers,
        subjects=subjects,
        topics=topics
    )


# ==========================================
# GENERATE STUDENT WEEKLY TIMETABLE
# ==========================================

@app.route(
    "/student/<int:student_id>/generate-timetable",
    methods=["POST"]
)
@student_required
def generate_timetable_route(student_id):

    if session.get("student_id") != student_id:
        return "Access denied.", 403

    try:
        success, message = generate_weekly_timetable(student_id)

        if success:
            flash(message, "success")
        else:
            flash(message, "warning")

    except Exception as error:
        print("Timetable generation error:", error)
        flash("Unable to generate timetable. Please try again.", "error")

    return redirect(
        url_for("student_timetable", student_id=student_id)
    )

if __name__ == "__main__":
    app.run(debug=True)