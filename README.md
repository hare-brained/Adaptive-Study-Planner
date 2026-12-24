# Adaptive Study Planner

A Flask web application that helps students organize GATE preparation around a
paper-specific curriculum, assessments, practice activity, and a personalized
weekly study timetable.

> **Project scope:** The application includes a catalog of 30 GATE paper codes,
> but the seeded, ready-to-use syllabus is currently for **GATE CS**. Other
> papers need their curriculum to be added by an administrator before students
> can receive subjects and topics. Quiz review questions and the current ML
> training data are not official GATE material or validated exam predictions.

## Table of Contents

- [Project Overview](#project-overview)
- [Features and Current Scope](#features-and-current-scope)
- [Technology Stack](#technology-stack)
- [System Requirements](#system-requirements)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Administrator Account Setup](#administrator-account-setup)
- [Student Guide](#student-guide)
- [Administrator Guide](#administrator-guide)
- [Database Structure](#database-structure)
- [Configuration and Security Notes](#configuration-and-security-notes)
- [Tests](#tests)
- [Troubleshooting](#troubleshooting)
- [Future Enhancements](#future-enhancements)
- [Project Information](#project-information)

## Project Overview

Adaptive Study Planner is an educational planning and progress-tracking
application built around GATE preparation. It brings a student's selected GATE
paper, allocated syllabus, quizzes, practice attempts, learning-risk estimates,
and study schedule into one place.

Preparing for a large technical syllabus can make it difficult to decide what
to study next or to keep a consistent routine. The application is intended to
help students:

- Break a supported paper's curriculum into subjects, topics, and subtopics.
- Record quiz and assessment results against topics.
- Review topic performance and identify areas that may need more attention.
- Generate a seven-day study schedule from available days, study-time
  preferences, and topic priorities.
- Track completed, skipped, and rescheduled study sessions.

The project is an educational prototype and planning aid. It does not replace
official GATE syllabi, past papers, coaching, or an exam-performance guarantee.

## Features and Current Scope

### Implemented

**Student accounts and profiles**

- Student registration and login with Werkzeug password hashing.
- Role-based Flask sessions for student and administrator sign-in.
- Selection of one of the 30 seeded GATE paper codes.
- A preparation profile with target year/date, start date, daily study hours,
  preferred study time and days, preparation level, phone number, and prior
  attempt/score.
- Existing students without a GATE profile are sent to profile onboarding
  after login.
- Students can update their profile. Changing the selected paper clears that
  student's paper-specific preparation records before allocating the new
  curriculum.
- Self-service account deletion.
- Password reset by email when SMTP is configured.

**Syllabus and learning**

- Initial GATE CS curriculum: 11 subjects, 72 topics, and their syllabus
  subtopics.
- Student-specific subject and topic allocations associated with shared
  curriculum records.
- Topic difficulty and estimated study durations.
- Admin-managed learning materials, including uploaded files, links, and
  text-based resources.
- Topic quizzes with four-option multiple-choice questions. Quiz attempts and
  individual responses are saved; quiz results also create an assessment
  record.
- Practice questions with text or numeric answers, configurable numeric
  tolerance, difficulty, and marks. Students can review attempt history and
  topic-level practice accuracy.
- Progress views for completed topic sessions and latest assessment results.
  Latest assessment percentages are grouped into simple labels: below 50% is
  weak, 50% to below 80% is moderate, and 80% or higher is strong.

**Adaptive prioritization and timetable**

- A saved Logistic Regression pipeline estimates whether a topic may need
  additional attention from assessment, quiz, study-session, difficulty, and
  exam-date features.
- Topic priority combines model-estimated risk, topic difficulty, and exam
  urgency.
- A weekly timetable generator schedules incomplete topics across the next
  seven days, using configured availability, daily study limits, session
  duration, break duration, and existing sessions.
- Students can view sessions, mark them completed or skipped, reschedule
  eligible sessions, and request automatic rescheduling of missed sessions.
- Rescheduling history and engagement summaries are available to the student.
- Reminder preferences can be saved with the study timetable.

**Administrator tools**

- Admin login and an overview dashboard with student, allocated-subject, topic,
  and learning-material counts, plus the five most recently registered
  students.
- Student directory with name, email, selected paper, registration date,
  search, subject management, and confirmed permanent deletion.
- Admin registration of student accounts.
- GATE curriculum management: add papers, subjects, topics, and subtopics;
  update subject information and topic difficulty.
- Management of learning materials, practice problems, and topic quiz
  questions.
- Student deletion removes the student's account and personal preparation
  records, while retaining shared curriculum and resources.

### Current implementation limits

| Area | Current behavior or limit |
| --- | --- |
| GATE syllabus coverage | Only CS has a complete seeded syllabus. Other catalog papers need administrator-provided content. |
| Quiz format | Four-option MCQ only. NAT questions, GATE negative marking, and timed mock exams are not implemented. |
| Quiz content | Seeded review questions are generated from syllabus subtopics; they are not official GATE questions or past papers. |
| ML predictions | The app uses Logistic Regression. The bundled training data is synthetically generated, so predictions are experimental and are not validated against real GATE outcomes. |
| Timetable scope | Weekly scheduling, completion, skipping, and rescheduling exist; dedicated revision plans and mock-exam sessions do not. |
| Reminders | Reminder preferences are stored. No separate email/SMS reminder delivery service is configured. |
| Admin analytics | The admin dashboard shows aggregate counts and recent registrations; a comprehensive cohort activity analytics dashboard is not implemented. |
| Production deployment | The app starts with Flask's development server and debug mode; production deployment hardening is still required. |

## Technology Stack

| Layer | Technologies actually used |
| --- | --- |
| Backend | Python, Flask 3.1.3, Werkzeug |
| Frontend | Jinja templates, HTML, CSS, and browser JavaScript |
| Database | SQLite through Python's built-in `sqlite3` module |
| Machine learning | scikit-learn pipelines with Logistic Regression, Random Forest, and Decision Tree training scripts |
| Data handling | pandas and NumPy |
| Model persistence | joblib; trained `.pkl` model pipelines are included |
| Email reset links | Python standard-library `smtplib`, `ssl`, and `email` modules using Gmail SMTP STARTTLS |

No separate database server, Node.js build step, frontend framework, or
`.env`-file loader is used by the application.

## System Requirements

- **Operating system:** Windows 10/11 is the recommended setup target, and
  PowerShell commands are provided below. The code uses portable Python and
  SQLite components, but other operating systems are not verified here.
- **Python:** Python 3.12 or newer. The dependency versions in
  [`requirements.txt`](./requirements.txt) require Python 3.12 or newer through
  NumPy. The development environment used for this project runs Python 3.15.2.
- **Git:** Required to clone the repository.
- **Browser:** A current browser with JavaScript enabled.
- **Database:** SQLite, included with the standard Python distribution; no
  separate database installation or credentials are needed.
- **Optional:** SMTP credentials are needed only to send password-reset emails.

## Project Structure

```text
Adaptive-Study-Planner/
├── app.py                         # Flask routes and application workflows
├── auth.py                        # Login-role decorators
├── create_admin.py                # Interactive administrator account setup
├── requirements.txt               # Pinned Python runtime dependencies
├── algorithms/
│   ├── engagement_analyzer.py     # Study-session engagement summaries
│   ├── prioritization.py          # Topic priority score and level
│   ├── timetable_generator.py     # Weekly scheduling and rescheduling
│   └── topic_ranker.py            # Example model-based topic ranking
├── database/
│   ├── db.py                      # SQLite path, connections, initialization
│   ├── schema.sql                 # Core tables and foreign keys
│   ├── gate_curriculum.py         # Paper catalog and initial CS syllabus
│   ├── quiz_question_bank.py      # Syllabus-based review question generation
│   ├── curriculum_difficulty.py  # Curriculum difficulty utility
│   └── migrate_to_gate.py         # Backup-first legacy curriculum migration
├── data/
│   ├── student_learning_data.csv  # Generated learning-model dataset
│   ├── train_data.csv             # Training split
│   ├── test_data.csv              # Evaluation split
│   └── model_comparison.csv       # Saved model comparison output
├── ml_engine/
│   ├── feature_extraction.py      # Features from student records
│   ├── predict.py                 # Prediction helper
│   ├── preprocessing.py           # Dataset split utility
│   ├── train_*.py                 # Classifier training scripts
│   ├── compare_models.py          # Offline model evaluation
│   └── *_model.pkl                # Bundled trained model pipelines
├── static/
│   ├── css/theme.css              # Shared styling
│   └── js/interactions.js         # Shared browser interactions
├── templates/                     # Flask/Jinja pages
├── uploads/
│   └── learning_materials/        # Runtime admin uploads; keep private
├── test_*.py                      # Unit and integration test modules
└── check_*.py, migrate_*.py, ...  # Maintenance, migration, and diagnostic scripts
```

The repository also contains historical one-off scripts at its root. They are
not part of the normal fresh-install sequence; inspect each script before
running it against a database with data you care about.

## Installation and Setup

Run commands from the repository root. The app loads model files by relative
path, and the database path is defined relative to the project.

### Step 1: Clone the repository

```powershell
git clone https://github.com/hare-brained/Adaptive-Study-Planner.git
```

This downloads the source code into `Adaptive-Study-Planner`.

### Step 2: Open the project folder

```powershell
cd .\Adaptive-Study-Planner
```

### Step 3: Create a virtual environment

Install Python 3.12 or newer and confirm the Python Launcher can find it:

```powershell
py -0p
```

Create an isolated environment with Python 3.12:

```powershell
py -3.12 -m venv .venv
```

If you installed a newer version such as Python 3.15 instead, replace `3.12`
with that installed version, for example `py -3.15 -m venv .venv`.

### Step 4: Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, either allow local scripts for your user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Then activate again. Alternatively, skip activation and run commands through
`.\.venv\Scripts\python.exe`.

### Step 5: Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The first command updates pip in the virtual environment. The second installs
the pinned Flask, data, and machine-learning packages. Python's standard
library supplies SQLite; there is no separate SQLite package to install.

### Step 6: Initialize the database

The app stores data in `study_planner.db` in the project root. There are no
database username, password, host, or port settings: this is a local SQLite
file. The initializer runs `database/schema.sql` and then
`database.gate_curriculum.initialize_gate_curriculum`. It creates missing
tables and seed records; it does **not** erase or reset existing records.

The repository may include a `study_planner.db` file. For a clean developer
database, first move that file outside the repository so the initializer can
create a new one. The following preserves the original file in your Windows
profile directory:

```powershell
if (Test-Path .\study_planner.db) {
    $backupPath = Join-Path $env:USERPROFILE (
        "study_planner-" + (Get-Date -Format "yyyyMMdd-HHmmss") + ".db"
    )
    Move-Item .\study_planner.db $backupPath
    Write-Host "Existing database preserved at $backupPath"
}
```

If the database does not exist, skip the move above. Then initialize the schema
and seed the GATE paper catalog and CS curriculum:

```powershell
python -m database.db
```

For a **fresh clone**, do not run the legacy migration scripts. In particular,
`python -m database.migrate_to_gate` is intended for an old database: it makes
a backup and deletes legacy preparation data. If you are upgrading an existing
database, back it up and review that script before proceeding. Its configured
backup location is `database/study_planner_pre_gate_backup.db`, and it refuses
to overwrite an existing backup.

### Step 7: Create an administrator account

After database initialization, use the interactive setup script described in
[Administrator Account Setup](#administrator-account-setup):

```powershell
python .\create_admin.py
```

### Step 8: Start the application

```powershell
python .\app.py
```

Run this from the repository root. `app.py` starts Flask's development server
in debug mode; use it for local development only, not for a public production
deployment.

### Step 9: Open the application

Visit **[http://127.0.0.1:5000/](http://127.0.0.1:5000/)**. The root route
redirects to the login page. The default Flask development-server port is
`5000`.

## Administrator Account Setup

The app does not provide a public admin registration form. Create an admin
after database initialization:

```powershell
python .\create_admin.py
```

The script asks for a name, email address, and password twice. Password input
is hidden while typing; the password must be at least eight characters. The
password is stored as a Werkzeug hash. Choose a unique admin email address.
If the email already exists, the script reports that an admin account with
that address is already present.

Sign in through the same login page as students; the account role sends admins
to the admin dashboard.

## Student Guide

1. Open the login page and follow the registration link.
2. Enter your name, email, and password, then choose the GATE paper you intend
   to prepare for.
3. Complete the preparation profile: target exam year/date, preparation start
   date, study hours, preferred study time and days, preparation level, phone
   number, and previous-attempt details.
4. Open your student curriculum dashboard. A student selecting CS receives the
   currently seeded subjects and topics. A paper without admin-entered
   curriculum may have no allocated subjects yet.
5. Open a subject and topic to review its subtopics and any learning materials
   attached to the shared curriculum.
6. Configure study limits and weekly available time in **Study Preferences**.
   The timetable generator uses these settings and the topic priorities to
   create sessions for the next seven days.
7. Attempt the available multiple-choice topic quiz. Submissions are stored
   with response details and become assessment history.
8. Use **Practice** for available text or numeric questions. The app checks
   numeric answers using the problem's configured tolerance and records
   attempts.
9. Review the curriculum progress, topic analysis, practice history, learning
   gap estimates, prediction history, and timetable.
10. Mark sessions completed or skipped, reschedule sessions, and review
    rescheduling history as needed.

Profile changes are available from the student navigation. Changing to a
different GATE paper clears that account's existing paper-specific preparation
records before reallocating subjects and topics.

## Administrator Guide

1. Sign in with an account created by `create_admin.py`.
2. Use **Admin Dashboard** for overall student, subject, topic, and material
   counts, and a short list of recently registered students.
3. Open **Student Management** to search the complete student directory, view
   each student's GATE paper and registration date, manage subjects, or
   permanently delete a student after reviewing the confirmation modal.
4. Open **GATE Curriculum** to add a paper, subject, topic, and subtopics or
   update subject details and topic difficulty. Populate non-CS papers before
   assigning them to students.
5. Use **Learning Materials** to attach uploads, URLs, or text-based resources
   to shared curriculum topics. Uploads are restricted to PDF, PPT/PPTX,
   DOC/DOCX, and TXT files, with a 20 MB request limit.
6. Use **Practice Problems** to create topic-linked text or numeric questions,
   answer tolerances, explanations, difficulty, and marks.
7. Use **Questions** to manage multiple-choice questions for allocated topics.

Admin deletion removes the student's account and their personal study,
assessment, quiz, practice-attempt, and scheduling data. It does not remove
shared curriculum topics, learning materials, or practice problem definitions.
There is no separate notification table or student-owner field for uploaded
learning materials in the current schema.

## Database Structure

The application uses a single SQLite file, `study_planner.db`. The following
tables are created by the schema and curriculum initializer:

| Tables | Purpose and main relationships |
| --- | --- |
| `students`, `admins` | Separate student and administrator accounts with hashed passwords. |
| `gate_papers`, `curriculum_schemes`, `departments` | Paper catalog and the legacy-compatible scheme/department structure used to group curricula. |
| `curriculum_subjects`, `curriculum_topics`, `curriculum_subtopics` | Shared paper syllabus hierarchy: paper scheme → subjects → topics → subtopics. |
| `student_gate_profiles`, `student_preferred_days`, `student_study_preferences`, `student_availability` | Student-selected paper, preparation details, study preferences, and weekly availability. Student profile rows reference student accounts; profiles also reference the selected paper. |
| `subjects`, `topics` | Per-student allocations. Allocated subjects reference a student and shared curriculum subject; allocated topics reference an allocated subject and shared curriculum topic. |
| `assessments`, `predictions` | Student results and topic-risk/priority predictions, linked to a student and allocated topic. |
| `quiz_questions`, `quiz_attempts`, `quiz_responses` | Topic questions, student quiz attempts, and each selected answer. |
| `learning_materials`, `practice_problems` | Shared resources attached to curriculum topics. Practice problems can be attempted by many students. |
| `practice_attempts` | Student-specific submissions and scores for shared practice problems. |
| `study_sessions`, `rescheduling_history` | Scheduled student/topic sessions and their rescheduling records. |
| `password_reset_tokens` | Hashed one-time password-reset tokens with account role, account ID, expiry, and use time. |

SQLite foreign-key enforcement is enabled by `database.db.get_connection()`.
The app's admin and student deletion workflows explicitly remove dependent
records in a transaction; shared curriculum and shared learning resources are
not student-owned.

## Configuration and Security Notes

### Password reset email (optional)

Password reset links are sent through Gmail SMTP STARTTLS on port 587. Configure
these variables in the same PowerShell window used to run Flask:

```powershell
$env:SMTP_HOST = "smtp.gmail.com"
$env:SMTP_PORT = "587"
$env:SMTP_USERNAME = "your-address@gmail.com"
$env:SMTP_PASSWORD = "your-google-app-password"
$env:SMTP_FROM_ADDRESS = "your-address@gmail.com"
$env:PUBLIC_BASE_URL = "http://127.0.0.1:5000"
python .\app.py
```

Use a Google App Password, not your regular Google password. For public
deployment, `PUBLIC_BASE_URL` must be the application's HTTPS address. The
reset link expires after 30 minutes, is single-use, and requests are limited
per account. See [`PASSWORD_RESET_SETUP.md`](./PASSWORD_RESET_SETUP.md) for
more details.

The app reads these settings directly from process environment variables; it
does not load a `.env` file. No database credentials or database environment
variables are required. The SQLite path is currently fixed in
`database/db.py`.

### Protect local and production data

- Never commit `.env` files, passwords, SMTP credentials, API keys, or other
  secrets. Do not put credentials in the README or source code.
- The app currently sets its Flask session key directly in `app.py`; it does
  not currently read a `SECRET_KEY` environment variable. Replace this
  development configuration with a securely managed secret before deploying
  publicly.
- `app.py` runs with `debug=True` when started directly. Do not expose that
  development server to the public internet.
- Treat `study_planner.db`, database backups, and `uploads/learning_materials/`
  as private because they can contain account data or uploaded documents.
- `.gitignore` excludes local environments, credentials, SQLite files, caches,
  and uploaded files. Ignore rules do not untrack files that Git already
  tracks; review existing tracked database snapshots and uploads separately
  before publishing or sharing the repository.
- The bundled model and CSV files are used by the application/training
  utilities; do not remove or ignore them unless replacing their usage.

## Tests

The project uses Python's built-in `unittest` framework; no pytest dependency is
required. From the project root, run the focused tests that use in-memory or
temporary databases:

```powershell
python -m unittest -v test_gate_curriculum test_gate_ml_features test_admin_delete_student test_delete_student_account
```

Some root-level diagnostic and legacy test scripts use the configured
`study_planner.db` directly. Review those scripts and use a disposable database
copy before running them if the database contains data you need to preserve.
The repository also has a password-reset test module; one SMTP-mock test in
that module currently fails in the checked-in test environment, so it is not
included in the passing focused-test command above.

## Troubleshooting

### `python` or `py` is not recognized

Install Python 3.12 or newer and enable **Add Python to PATH** in the Windows
installer. Close and reopen PowerShell, then check:

```powershell
py --version
py -0p
```

You can use the full interpreter path if Python is installed but not on PATH.

### PowerShell refuses to activate `.venv`

Use the per-user policy, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
```

Or skip activation and run, for example,
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

### `ModuleNotFoundError`

Confirm the virtual environment is active and install packages with its Python:

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

If the wrong Python is active, use
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.

### Missing table or database initialization error

Run the initializer from the repository root:

```powershell
python -m database.db
```

It creates missing tables and seeds GATE curriculum data, but it does not
migrate every arbitrary legacy schema or reset existing content. Back up an
existing database before applying a migration; do not run the GATE cleanup
migration on a fresh install.

### Unable to open the database

Check that the current user can write to the project folder and that no other
process has locked the SQLite database. The application creates the database
at the project root; it does not connect to a remote database server.

### Port 5000 is already in use

Stop the other local service using the port, or change the `app.run` port in
`app.py` for local development. If the port is changed, open the matching
`http://127.0.0.1:<port>/` address.

### Password reset email is not delivered

Password reset email requires valid Gmail SMTP variables, an App Password, and
STARTTLS on port 587. Check the settings in
[`PASSWORD_RESET_SETUP.md`](./PASSWORD_RESET_SETUP.md) and restart Flask in the
PowerShell window where those variables are set. Registration, login, and the
rest of the app do not require SMTP configuration.

### A paper has no subjects or topics

Only the seeded CS curriculum is complete by default. An administrator must
populate another paper's curriculum through **GATE Curriculum** before
students using that paper can receive its subjects and topics.

## Future Enhancements

These are possible next steps, not features currently delivered:

- Add and validate complete curricula for the other catalogued GATE papers.
- Add official, properly licensed question sets, NAT support, negative marking,
  and full-length mock examinations.
- Validate and retrain learning-risk models against consented, representative
  real learning outcomes; report suitable model-quality metrics.
- Add explicit revision plans and mock-exam sessions to timetable generation.
- Integrate actual reminder delivery and richer notification controls.
- Move Flask secrets and deployment settings to secure environment-based
  configuration, and run behind a production WSGI server.
- Add automated curriculum import, backup/restore workflows, and database
  migrations for schema changes.

## Project Information

- **Project name:** Adaptive Study Planner
- **Description:** A web-based GATE study planning and learning-progress
  prototype.
- **Key objectives:** Organize a paper-specific syllabus, record learning
  activity, help surface topics for additional review, and generate a
  preference-aware weekly study schedule.
- **Repository:** [hare-brained/Adaptive-Study-Planner](https://github.com/hare-brained/Adaptive-Study-Planner)
- **Academic attribution:** The checked-in project documentation does not
  identify a college, course, student authors, or contributors. No such
  information is inferred here.
