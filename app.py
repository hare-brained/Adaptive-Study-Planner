from werkzeug.security import generate_password_hash
from algorithms.timetable_generator import generate_weekly_timetable
from auth import admin_required, student_required, login_required
from algorithms.engagement_analyzer import analyze_engagement
from flask import Flask, render_template, request, redirect, url_for, send_file, abort, flash
import os

from flask import session
from werkzeug.security import check_password_hash
import uuid
from flask import request, jsonify
from werkzeug.utils import secure_filename
import pandas as pd
import joblib
from datetime import date, timedelta
from database.db import get_connection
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

@app.route("/login", methods=["GET", "POST"])
def login():

    message = ""

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_connection()

        try:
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

                    return redirect(
                        url_for(
                            "student_curriculum",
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


@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():

    message = ""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Retrieve available academic schemes
        cursor.execute("""
            SELECT scheme_id, scheme_name
            FROM curriculum_schemes
            ORDER BY scheme_name
        """)

        schemes = cursor.fetchall()

        # Retrieve available departments
        cursor.execute("""
            SELECT department_id, department_name, department_code
            FROM departments
            ORDER BY department_name
        """)

        departments = cursor.fetchall()

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            semester = request.form.get("semester", "")
            scheme_id = request.form.get("scheme_id", "")
            department_id = request.form.get("department_id", "")

            try:
                # Validate basic information
                if not name or not email:
                    raise ValueError("Name and email are required.")

                if len(name) > 100:
                    raise ValueError("Name must not exceed 100 characters.")

                # Validate password
                if len(password) < 8:
                    raise ValueError("Password must contain at least 8 characters.")

                if password != confirm_password:
                    raise ValueError("Passwords do not match.")

                # Validate academic information
                semester = int(semester)
                scheme_id = int(scheme_id)
                department_id = int(department_id)

                if not 1 <= semester <= 8:
                    raise ValueError("Invalid semester.")

                # Validate academic scheme
                cursor.execute("""
                    SELECT scheme_name
                    FROM curriculum_schemes
                    WHERE scheme_id = ?
                """, (scheme_id,))

                scheme = cursor.fetchone()

                # Validate department
                cursor.execute("""
                    SELECT department_name, department_code
                    FROM departments
                    WHERE department_id = ?
                """, (department_id,))

                department = cursor.fetchone()

                if not scheme or not department:
                    raise ValueError("Invalid scheme or department.")

                branch = department[1]

                # Securely hash the password
                password_hash = generate_password_hash(password)

                # Register student account
                cursor.execute("""
                    INSERT INTO students (
                        name,
                        email,
                        branch,
                        semester,
                        scheme_id,
                        department_id,
                        password_hash
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    name,
                    email,
                    branch,
                    semester,
                    scheme_id,
                    department_id,
                    password_hash
                ))

                student_id = cursor.lastrowid

                # Find compulsory subjects for this student
                cursor.execute("""
                    SELECT
                        curriculum_subject_id,
                        subject_name
                    FROM curriculum_subjects
                    WHERE scheme_id = ?
                    AND department_id = ?
                    AND semester = ?
                    AND is_elective = 0
                    ORDER BY subject_code
                """, (
                    scheme_id,
                    department_id,
                    semester
                ))

                curriculum_subjects = cursor.fetchall()

                allocated_subjects = 0
                allocated_topics = 0

                # Allocate subjects and their topics
                for curriculum_subject in curriculum_subjects:

                    curriculum_subject_id = curriculum_subject[0]
                    subject_name = curriculum_subject[1]

                    # Create student-specific subject
                    cursor.execute("""
                        INSERT INTO subjects (
                            student_id,
                            subject_name,
                            curriculum_subject_id
                        )
                        VALUES (?, ?, ?)
                    """, (
                        student_id,
                        subject_name,
                        curriculum_subject_id
                    ))

                    subject_id = cursor.lastrowid

                    allocated_subjects += 1

                    # Retrieve central curriculum topics
                    cursor.execute("""
                        SELECT
                            curriculum_topic_id,
                            topic_name,
                            difficulty
                        FROM curriculum_topics
                        WHERE curriculum_subject_id = ?
                        ORDER BY module_number, curriculum_topic_id
                    """, (curriculum_subject_id,))

                    curriculum_topics = cursor.fetchall()

                    # Create student-specific topics
                    for curriculum_topic in curriculum_topics:

                        curriculum_topic_id = curriculum_topic[0]
                        topic_name = curriculum_topic[1]
                        difficulty = curriculum_topic[2]

                        cursor.execute("""
                            INSERT INTO topics (
                                subject_id,
                                topic_name,
                                difficulty,
                                curriculum_topic_id
                            )
                            VALUES (?, ?, ?, ?)
                        """, (
                            subject_id,
                            topic_name,
                            difficulty,
                            curriculum_topic_id
                        ))

                        allocated_topics += 1

                # Registration success message
                if allocated_subjects == 0:

                    message = (
                        f"Account created successfully for {name}! "
                        "Curriculum allocation is pending."
                    )

                else:

                    message = (
                        f"Account created successfully for {name}! "
                        f"{allocated_subjects} subjects and "
                        f"{allocated_topics} topics allocated automatically."
                    )

                # Commit account and curriculum allocation together
                connection.commit()

            except ValueError as e:

                connection.rollback()
                message = str(e)

            except Exception as e:

                connection.rollback()

                if "UNIQUE constraint failed" in str(e):
                    message = "This email is already registered."
                else:
                    message = "Registration failed: " + str(e)

    finally:
        connection.close()

    return render_template(
        "register.html",
        message=message,
        schemes=schemes,
        departments=departments
    )
# =====================================
# MAIN DASHBOARD
# =====================================

@app.route("/")
def home():

    connection = get_connection()

    try:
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
                st.branch,
                st.semester,
                s.subject_id,
                s.subject_name,
                t.topic_id,
                t.topic_name,
                t.difficulty
            FROM students st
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
        cursor = connection.cursor()

        # STUDENT INFORMATION
        cursor.execute("""
            SELECT
                s.student_id,
                s.name,
                s.email,
                s.branch,
                s.semester,
                sch.scheme_name,
                d.department_name
            FROM students s
            LEFT JOIN curriculum_schemes sch
                ON s.scheme_id = sch.scheme_id
            LEFT JOIN departments d
                ON s.department_id = d.department_id
            WHERE s.student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if student is None:
            return "Student not found", 404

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
            subjects=subjects,

            total_subjects=total_subjects,
            total_topics=total_topics,
            completed_topics=completed_topics,
            overall_progress=round(overall_progress, 1),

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
@student_required
def manage_subjects(student_id):

    # Ensure the student can access only their own subjects
    if session.get("student_id") != student_id:
        return "Access denied.", 403

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Check whether student exists
        cursor.execute("""
            SELECT student_id, name, branch, semester
            FROM students
            WHERE student_id = ?
        """, (student_id,))

        student = cursor.fetchone()

        if student is None:
            return "Student not found", 404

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
                cs.subject_code,
                cs.subject_name,
                ct.module_number,
                ct.topic_name
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            ORDER BY
                cs.semester,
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
                cs.subject_code
            FROM learning_materials lm
            JOIN curriculum_topics ct
                ON lm.curriculum_topic_id =
                   ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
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

        cursor.execute("""
            DELETE FROM learning_materials
            WHERE material_id = ?
        """, (material_id,))

        connection.commit()

        # Remove uploaded file if it exists
        if material[0]:
            file_path = os.path.abspath(material[0])
            upload_folder = os.path.abspath(
                app.config["UPLOAD_FOLDER"]
            )

            if (
                os.path.commonpath([file_path, upload_folder]) == upload_folder
                and os.path.isfile(file_path)
            ):
                os.remove(file_path)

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
                cs.subject_code,
                cs.subject_name,
                ct.module_number,
                ct.topic_name
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
            ORDER BY
                cs.semester,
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
                cs.subject_name
            FROM practice_problems pp
            JOIN curriculum_topics ct
                ON pp.curriculum_topic_id =
                   ct.curriculum_topic_id
            JOIN curriculum_subjects cs
                ON ct.curriculum_subject_id =
                   cs.curriculum_subject_id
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
def study_preferences(student_id):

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
def student_practice(student_id, curriculum_topic_id):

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
def take_quiz(student_id, topic_id):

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

                if not missing:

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
def learning_analysis(student_id, topic_id):

    connection = get_connection()

    try:
        # Extract actual student learning features
        features, missing = extract_features(
            connection=connection,
            student_id=student_id,
            topic_id=topic_id
        )

        # Check whether all required features are available
        if missing:
            return (
                "<h2>Insufficient Learning Data</h2>"
                "<p>Missing features:</p>"
                + "<br>".join(missing),
                400
            )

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
               # Save prediction in database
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
        return f"""
        <h2>Student Learning Analysis</h2>

        <p>Prediction: {prediction}</p>

        <p>Learning Risk: {risk * 100:.2f}%</p>

        <p>Priority Score: {priority:.4f}</p>

        <p>Priority Level: {level}</p>
        """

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
def complete_study_session(student_id, session_id):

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
def skip_study_session(student_id, session_id):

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
def reschedule_study_session(student_id, session_id):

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
def automatic_reschedule(student_id):

    # Step 1: Detect missed sessions
    missed_count = detect_missed_sessions(student_id)

    # Step 2: Reschedule missed sessions
    result = auto_reschedule_missed_sessions(student_id)

    message = (
        f"Newly detected: {missed_count}. "
        f"Successfully rescheduled: {result['rescheduled']}. "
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
def update_reminders(student_id):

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
def rescheduling_history(student_id):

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
            SELECT student_id, name, email, branch, semester
            FROM students
            ORDER BY student_id DESC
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