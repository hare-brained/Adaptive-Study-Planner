-- 1. STUDENTS TABLE

CREATE TABLE IF NOT EXISTS students (
    student_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    branch TEXT,
    semester INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- 2. SUBJECTS TABLE

CREATE TABLE IF NOT EXISTS subjects (
    subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    subject_name TEXT NOT NULL,

    FOREIGN KEY (student_id)
    REFERENCES students(student_id)
);


-- 3. TOPICS TABLE

CREATE TABLE IF NOT EXISTS topics (
    topic_id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    topic_name TEXT NOT NULL,
    difficulty INTEGER CHECK(difficulty BETWEEN 1 AND 5),

    FOREIGN KEY (subject_id)
    REFERENCES subjects(subject_id)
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

    FOREIGN KEY (student_id)
    REFERENCES students(student_id),

    FOREIGN KEY (topic_id)
    REFERENCES topics(topic_id)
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