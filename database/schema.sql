-- 1. STUDENTS TABLE

CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. SUBJECTS TABLE

CREATE TABLE IF NOT EXISTS subjects (
    subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_name TEXT NOT NULL,
    exam_date DATE,
    curriculum_subject_id INTEGER,

    FOREIGN KEY (student_id)
        REFERENCES students(student_id),
    FOREIGN KEY (curriculum_subject_id)
        REFERENCES curriculum_subjects(curriculum_subject_id)
);


-- 3. TOPICS TABLE

CREATE TABLE IF NOT EXISTS topics (
    topic_id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    topic_name TEXT NOT NULL,
    difficulty INTEGER CHECK(difficulty BETWEEN 1 AND 5),
    curriculum_topic_id INTEGER,

    FOREIGN KEY (subject_id)
        REFERENCES subjects(subject_id),
    FOREIGN KEY (curriculum_topic_id)
        REFERENCES curriculum_topics(curriculum_topic_id)
);


-- 4. ASSESSMENTS TABLE

CREATE TABLE IF NOT EXISTS assessments (
    assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    score REAL NOT NULL,
    total_marks REAL NOT NULL,
    response_time REAL,
    assessment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id)
    REFERENCES students(student_id),

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
);


-- 5. PREDICTIONS TABLE

CREATE TABLE IF NOT EXISTS predictions (
    prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    risk_probability REAL NOT NULL,
    priority_score REAL NOT NULL,
    priority_level TEXT,
    model_name TEXT,
    prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id)
    REFERENCES students(student_id),

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
);


-- 6. STUDY SESSIONS TABLE

CREATE TABLE IF NOT EXISTS study_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    scheduled_date DATE,
    duration_minutes INTEGER,
    status TEXT DEFAULT 'Pending',
    start_time TEXT,
    end_time TEXT,
    original_scheduled_date DATE,
    completed_at TIMESTAMP,

    FOREIGN KEY (student_id)
    REFERENCES students(student_id),

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
);

CREATE TABLE IF NOT EXISTS student_study_preferences (
    preference_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL UNIQUE,
    max_daily_minutes INTEGER DEFAULT 180,
    preferred_session_minutes INTEGER DEFAULT 45,
    break_minutes INTEGER DEFAULT 10,
    reminder_enabled INTEGER DEFAULT 1,
    reminder_minutes_before INTEGER DEFAULT 15,
    FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS student_availability (
    availability_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    day_of_week TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON DELETE CASCADE,
    UNIQUE (student_id, day_of_week)
);

-- 7. QUIZ QUESTIONS

CREATE TABLE IF NOT EXISTS quiz_questions (
    question_id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER NOT NULL,
    question_text TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL
        CHECK(correct_option IN ('A', 'B', 'C', 'D')),
    explanation TEXT,

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
);


-- 8. QUIZ ATTEMPTS

CREATE TABLE IF NOT EXISTS quiz_attempts (
    quiz_attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    topic_id INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    correct_answers INTEGER NOT NULL,
    accuracy REAL NOT NULL,
    attempt_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (student_id)
    REFERENCES students(student_id),

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
);


-- 9. QUIZ RESPONSES

CREATE TABLE IF NOT EXISTS quiz_responses (
    response_id INTEGER PRIMARY KEY AUTOINCREMENT,
    quiz_attempt_id INTEGER NOT NULL,
    question_id INTEGER NOT NULL,
    selected_option TEXT NOT NULL,
    is_correct INTEGER NOT NULL,

    FOREIGN KEY (quiz_attempt_id)
    REFERENCES quiz_attempts(quiz_attempt_id),

    FOREIGN KEY (question_id)
    REFERENCES quiz_questions(question_id)
);

-- 10. CURRICULUM SCHEMES

CREATE TABLE IF NOT EXISTS curriculum_schemes (
    scheme_id INTEGER PRIMARY KEY AUTOINCREMENT,
    scheme_name TEXT UNIQUE NOT NULL,
    description TEXT
);


-- 11. DEPARTMENTS

CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT UNIQUE NOT NULL,
    department_code TEXT UNIQUE NOT NULL
);


-- 12. CENTRAL CURRICULUM SUBJECTS

CREATE TABLE IF NOT EXISTS curriculum_subjects (
    curriculum_subject_id INTEGER PRIMARY KEY AUTOINCREMENT,

    scheme_id INTEGER NOT NULL,
    department_id INTEGER NOT NULL,
    semester INTEGER NOT NULL,

    subject_code TEXT,
    subject_name TEXT NOT NULL,

    course_category TEXT DEFAULT 'Program Core',
    credits REAL DEFAULT 0,

    is_elective INTEGER DEFAULT 0
        CHECK(is_elective IN (0, 1)),

    elective_group TEXT,

    FOREIGN KEY (scheme_id)
        REFERENCES curriculum_schemes(scheme_id),

    FOREIGN KEY (department_id)
        REFERENCES departments(department_id),

    UNIQUE (scheme_id, department_id, semester, subject_code)
);


-- 13. CENTRAL CURRICULUM TOPICS

CREATE TABLE IF NOT EXISTS curriculum_topics (
    curriculum_topic_id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_subject_id INTEGER NOT NULL,
    module_number INTEGER NOT NULL,
    topic_name TEXT NOT NULL,

    difficulty INTEGER DEFAULT 3
        CHECK(difficulty BETWEEN 1 AND 5),

    estimated_duration_minutes INTEGER DEFAULT 60,

    FOREIGN KEY (curriculum_subject_id)
        REFERENCES curriculum_subjects(curriculum_subject_id)
);

CREATE TABLE IF NOT EXISTS learning_materials (
    material_id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_topic_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    material_type TEXT NOT NULL
        CHECK(material_type IN (
            'PDF', 'PPT', 'VIDEO', 'NOTES', 'QUESTION', 'PRACTICE',
            'REFERENCE', 'OTHER'
        )),
    description TEXT,
    file_path TEXT,
    external_url TEXT,
    content_text TEXT,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (curriculum_topic_id)
        REFERENCES curriculum_topics(curriculum_topic_id)
);

CREATE TABLE IF NOT EXISTS practice_problems (
    problem_id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_topic_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    problem_text TEXT NOT NULL,
    answer_type TEXT NOT NULL DEFAULT 'TEXT'
        CHECK(answer_type IN ('TEXT', 'NUMERIC')),
    expected_answer TEXT NOT NULL,
    tolerance REAL DEFAULT 0,
    solution TEXT,
    explanation TEXT,
    difficulty INTEGER DEFAULT 3 CHECK(difficulty BETWEEN 1 AND 5),
    marks REAL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (curriculum_topic_id)
        REFERENCES curriculum_topics(curriculum_topic_id)
);

CREATE TABLE IF NOT EXISTS practice_attempts (
    attempt_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    problem_id INTEGER NOT NULL,
    submitted_answer TEXT NOT NULL,
    is_correct INTEGER NOT NULL CHECK(is_correct IN (0, 1)),
    marks_obtained REAL DEFAULT 0,
    attempt_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (problem_id) REFERENCES practice_problems(problem_id)
);

CREATE TABLE IF NOT EXISTS rescheduling_history (
    history_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,
    original_date DATE,
    original_start_time TEXT,
    original_end_time TEXT,
    new_date DATE,
    new_start_time TEXT,
    new_end_time TEXT,
    reason TEXT NOT NULL,
    rescheduled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES study_sessions(session_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id)
);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    token_hash TEXT PRIMARY KEY,
    account_role TEXT NOT NULL CHECK(account_role IN ('student', 'admin')),
    account_id INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    used_at INTEGER
);

-- GATE papers map to the existing reusable curriculum subject/topic structure.
CREATE TABLE IF NOT EXISTS gate_papers (
    paper_id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_code TEXT NOT NULL UNIQUE,
    paper_name TEXT NOT NULL,
    curriculum_scheme_id INTEGER NOT NULL UNIQUE,
    curriculum_ready INTEGER NOT NULL DEFAULT 0
        CHECK(curriculum_ready IN (0, 1)),
    active INTEGER NOT NULL DEFAULT 1
        CHECK(active IN (0, 1)),
    FOREIGN KEY (curriculum_scheme_id)
        REFERENCES curriculum_schemes(scheme_id)
);

CREATE TABLE IF NOT EXISTS student_gate_profiles (
    student_id INTEGER PRIMARY KEY,
    paper_id INTEGER NOT NULL,
    phone_number TEXT,
    target_exam_year INTEGER NOT NULL,
    target_exam_date DATE,
    preparation_start_date DATE,
    daily_study_hours REAL NOT NULL
        CHECK(daily_study_hours > 0 AND daily_study_hours <= 24),
    preferred_study_time TEXT NOT NULL
        CHECK(preferred_study_time IN
            ('Morning', 'Afternoon', 'Evening', 'Night', 'Flexible')),
    preparation_level TEXT NOT NULL
        CHECK(preparation_level IN ('Beginner', 'Intermediate', 'Advanced')),
    previous_attempt INTEGER NOT NULL DEFAULT 0
        CHECK(previous_attempt IN (0, 1)),
    previous_score REAL,
    FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON DELETE CASCADE,
    FOREIGN KEY (paper_id) REFERENCES gate_papers(paper_id)
);

CREATE TABLE IF NOT EXISTS student_preferred_days (
    student_id INTEGER NOT NULL,
    day_of_week TEXT NOT NULL,
    PRIMARY KEY (student_id, day_of_week),
    FOREIGN KEY (student_id) REFERENCES students(student_id)
        ON DELETE CASCADE
);