"""Seed the configurable GATE paper catalog and the initial CS syllabus."""

GATE_PAPERS = (
    ("AE", "Aerospace Engineering"),
    ("AG", "Agricultural Engineering"),
    ("AR", "Architecture and Planning"),
    ("BM", "Biomedical Engineering"),
    ("BT", "Biotechnology"),
    ("CE", "Civil Engineering"),
    ("CH", "Chemical Engineering"),
    ("CS", "Computer Science and Information Technology"),
    ("CY", "Chemistry"),
    ("DA", "Data Science and Artificial Intelligence"),
    ("EC", "Electronics and Communication Engineering"),
    ("EE", "Electrical Engineering"),
    ("ES", "Environmental Science and Engineering"),
    ("EY", "Ecology and Evolution"),
    ("GE", "Geomatics Engineering"),
    ("GG", "Geology and Geophysics"),
    ("IN", "Instrumentation Engineering"),
    ("MA", "Mathematics"),
    ("ME", "Mechanical Engineering"),
    ("MN", "Mining Engineering"),
    ("MT", "Metallurgical Engineering"),
    ("NM", "Naval Architecture and Marine Engineering"),
    ("PE", "Petroleum Engineering"),
    ("PH", "Physics"),
    ("PI", "Production and Industrial Engineering"),
    ("ST", "Statistics"),
    ("TF", "Textile Engineering and Fibre Science"),
    ("XE", "Engineering Sciences"),
    ("XH", "Humanities and Social Sciences"),
    ("XL", "Life Sciences"),
)

CS_SYLLABUS = (
    (
        "Engineering Mathematics",
        "GEM",
        (
            ("Discrete Mathematics", 4, ("Logic", "Sets and relations", "Combinatorics", "Graph theory")),
            ("Linear Algebra", 3, ("Matrices", "Determinants", "Systems of linear equations")),
            ("Calculus", 3, ("Limits and continuity", "Differentiation", "Integration")),
            ("Probability and Statistics", 3, ("Random variables", "Distributions", "Descriptive statistics")),
        ),
    ),
    (
        "Digital Logic",
        "GDL",
        (
            ("Boolean Algebra", 3, ("Boolean functions", "Canonical forms", "Minimization")),
            ("Combinational Circuits", 3, ("Number systems", "Arithmetic circuits", "Multiplexers and decoders")),
            ("Sequential Circuits", 4, ("Latches and flip-flops", "Counters", "Finite-state machines")),
            ("Number Representation", 3, ("Signed integers", "Floating-point representation", "Arithmetic")),
        ),
    ),
    (
        "Computer Organization and Architecture",
        "GCOA",
        (
            ("Machine Instructions", 3, ("Instruction formats", "Instruction sequencing")),
            ("Addressing Modes", 3, ("Address calculation", "Operand addressing")),
            ("ALU", 3, ("Integer arithmetic", "Arithmetic logic unit design")),
            ("CPU Organization", 4, ("Datapath", "Control unit", "Interrupts")),
            ("Pipelining", 5, ("Pipeline hazards", "Throughput and speedup")),
            ("Memory Hierarchy", 4, ("Locality", "Cache and main memory")),
            ("Cache Memory", 4, ("Mapping techniques", "Replacement and write policies")),
            ("Input/Output Organization", 3, ("I/O interfaces", "DMA", "Interrupt-driven I/O")),
        ),
    ),
    (
        "Programming and Data Structures",
        "GPDS",
        (
            ("C Programming", 3, ("Types and expressions", "Pointers", "Functions and storage")),
            ("Recursion", 3, ("Recursive definitions", "Recurrence relations")),
            ("Arrays", 2, ("Array operations", "Searching in arrays")),
            ("Linked Lists", 3, ("List operations", "Doubly and circular lists")),
            ("Stacks", 2, ("Stack operations", "Applications")),
            ("Queues", 2, ("Queue operations", "Circular queues")),
            ("Trees", 3, ("Tree traversals", "Binary trees")),
            ("Binary Search Trees", 4, ("Search and insertion", "Deletion and traversal")),
            ("Heaps", 4, ("Heap operations", "Priority queues")),
            ("Graphs", 4, ("Representations", "Graph traversals")),
        ),
    ),
    (
        "Algorithms",
        "GAL",
        (
            ("Searching", 2, ("Linear search", "Binary search")),
            ("Sorting", 3, ("Comparison sorts", "Lower bounds")),
            ("Hashing", 3, ("Hash functions", "Collision resolution")),
            ("Asymptotic Complexity", 4, ("Asymptotic notation", "Recurrences", "Complexity analysis")),
            ("Greedy Algorithms", 4, ("Greedy choice", "Correctness proofs")),
            ("Dynamic Programming", 5, ("Optimal substructure", "Memoization and tabulation")),
            ("Graph Algorithms", 5, ("Shortest paths", "Minimum spanning trees", "Topological ordering")),
        ),
    ),
    (
        "Theory of Computation",
        "GTOC",
        (
            ("Regular Languages", 3, ("Regular expressions", "Closure properties")),
            ("Finite Automata", 3, ("DFA", "NFA", "Automata minimization")),
            ("Context-Free Grammars", 4, ("Derivations", "Ambiguity", "Normal forms")),
            ("Pushdown Automata", 4, ("PDA and CFLs", "Deterministic PDA")),
            ("Turing Machines", 4, ("Turing machine models", "Decidability")),
            ("Undecidability", 5, ("Reducibility", "Undecidable problems")),
        ),
    ),
    (
        "Compiler Design",
        "GCD",
        (
            ("Lexical Analysis", 2, ("Tokens and patterns", "Finite automata in scanners")),
            ("Parsing", 4, ("Top-down parsing", "Bottom-up parsing")),
            ("Syntax-Directed Translation", 3, ("Attribute grammars", "Translation schemes")),
            ("Runtime Environments", 3, ("Activation records", "Parameter passing")),
            ("Intermediate Code Generation", 3, ("Intermediate representations", "Control-flow translation")),
            ("Code Optimization", 4, ("Data-flow analysis", "Local and global optimization")),
        ),
    ),
    (
        "Operating Systems",
        "GOS",
        (
            ("Processes", 3, ("Process states", "Inter-process communication")),
            ("Threads", 2, ("Thread models", "Concurrency")),
            ("CPU Scheduling", 3, ("Scheduling criteria", "Scheduling algorithms")),
            ("Synchronization", 4, ("Locks and semaphores", "Classical synchronization problems")),
            ("Deadlocks", 4, ("Deadlock characterization", "Prevention and avoidance")),
            ("Memory Management", 4, ("Partitioning", "Paging and segmentation")),
            ("Virtual Memory", 5, ("Demand paging", "Page replacement")),
            ("File Systems", 3, ("File allocation", "Directories and access methods")),
        ),
    ),
    (
        "Databases",
        "GDB",
        (
            ("ER Model", 2, ("Entities and relationships", "ER-to-relational mapping")),
            ("Relational Model", 2, ("Keys and integrity constraints", "Relational schemas")),
            ("SQL", 2, ("Queries", "Joins and aggregation")),
            ("Relational Algebra", 3, ("Relational operators", "Query equivalence")),
            ("Normalization", 4, ("Functional dependencies", "Normal forms")),
            ("Transactions", 4, ("Serializability", "Concurrency control and recovery")),
            ("Indexing", 3, ("B-trees", "Hash indexes")),
        ),
    ),
    (
        "Computer Networks",
        "GCN",
        (
            ("Network Architecture", 2, ("Layered models", "Network performance")),
            ("Data Link Layer", 3, ("Framing and error control", "Flow control")),
            ("MAC", 3, ("Multiple access protocols", "Ethernet")),
            ("IP Addressing", 3, ("IPv4 and subnetting", "IPv6")),
            ("Routing", 4, ("Routing algorithms", "Routing protocols")),
            ("Transport Layer", 3, ("Reliable delivery", "Flow and congestion control")),
            ("TCP and UDP", 3, ("TCP mechanisms", "UDP and sockets")),
            ("Application Layer", 2, ("DNS and HTTP", "Email and file transfer")),
            ("Network Security Basics", 3, ("Cryptographic primitives", "Network security protocols")),
        ),
    ),
    (
        "General Aptitude",
        "GA",
        (
            ("Verbal Aptitude", 2, ("Grammar and usage", "Reading comprehension")),
            ("Quantitative Aptitude", 2, ("Numerical computation", "Data interpretation")),
            ("Analytical Aptitude", 2, ("Logical reasoning", "Spatial aptitude")),
        ),
    ),
)


def initialize_gate_curriculum(connection):
    """Create missing GATE catalog entries and idempotently seed the CS syllabus."""
    cursor = connection.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS curriculum_subtopics (
            subtopic_id INTEGER PRIMARY KEY AUTOINCREMENT,
            curriculum_topic_id INTEGER NOT NULL,
            subtopic_name TEXT NOT NULL,
            difficulty INTEGER DEFAULT 3
                CHECK(difficulty BETWEEN 1 AND 5),
            estimated_duration_minutes INTEGER DEFAULT 30,
            FOREIGN KEY (curriculum_topic_id)
                REFERENCES curriculum_topics(curriculum_topic_id),
            UNIQUE (curriculum_topic_id, subtopic_name)
        )
    """)
    cursor.execute("""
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
        )
    """)
    cursor.execute("""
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
                CHECK(preparation_level IN
                    ('Beginner', 'Intermediate', 'Advanced')),
            previous_attempt INTEGER NOT NULL DEFAULT 0
                CHECK(previous_attempt IN (0, 1)),
            previous_score REAL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
                ON DELETE CASCADE,
            FOREIGN KEY (paper_id) REFERENCES gate_papers(paper_id)
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_preferred_days (
            student_id INTEGER NOT NULL,
            day_of_week TEXT NOT NULL,
            PRIMARY KEY (student_id, day_of_week),
            FOREIGN KEY (student_id) REFERENCES students(student_id)
                ON DELETE CASCADE
        )
    """)
    cursor.execute("""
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
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS student_availability (
            availability_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            day_of_week TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            FOREIGN KEY (student_id) REFERENCES students(student_id)
                ON DELETE CASCADE,
            UNIQUE (student_id, day_of_week)
        )
    """)

    cursor.execute("""
        INSERT OR IGNORE INTO departments (department_name, department_code)
        VALUES ('GATE Curriculum', 'GATE')
    """)
    cursor.execute(
        "SELECT department_id FROM departments WHERE department_code = 'GATE'"
    )
    department_id = cursor.fetchone()[0]

    for paper_code, paper_name in GATE_PAPERS:
        scheme_name = "GATE {} - {}".format(paper_code, paper_name)
        cursor.execute("""
            INSERT OR IGNORE INTO curriculum_schemes
                (scheme_name, description)
            VALUES (?, ?)
        """, (scheme_name, "GATE paper " + paper_code))
        cursor.execute(
            "SELECT scheme_id FROM curriculum_schemes WHERE scheme_name = ?",
            (scheme_name,)
        )
        scheme_id = cursor.fetchone()[0]
        cursor.execute("""
            INSERT OR IGNORE INTO gate_papers
                (paper_code, paper_name, curriculum_scheme_id, curriculum_ready)
            VALUES (?, ?, ?, ?)
        """, (paper_code, paper_name, scheme_id, int(paper_code == "CS")))
        cursor.execute("""
            UPDATE gate_papers
            SET paper_name = ?, curriculum_ready = ?
            WHERE paper_code = ?
        """, (paper_name, int(paper_code == "CS"), paper_code))

    cursor.execute(
        "SELECT paper_id, curriculum_scheme_id FROM gate_papers WHERE paper_code = 'CS'"
    )
    cs_paper_id, cs_scheme_id = cursor.fetchone()

    for position, (subject_name, subject_code, topics) in enumerate(CS_SYLLABUS, 1):
        cursor.execute("""
            INSERT OR IGNORE INTO curriculum_subjects (
                scheme_id, department_id, semester, subject_code, subject_name,
                course_category, credits, is_elective
            )
            VALUES (?, ?, 1, ?, ?, 'GATE Core', 0, 0)
        """, (cs_scheme_id, department_id, subject_code, subject_name))
        cursor.execute("""
            SELECT curriculum_subject_id
            FROM curriculum_subjects
            WHERE scheme_id = ? AND department_id = ? AND semester = 1
              AND subject_code = ?
        """, (cs_scheme_id, department_id, subject_code))
        curriculum_subject_id = cursor.fetchone()[0]

        for module_number, (topic_name, difficulty, subtopics) in enumerate(topics, 1):
            cursor.execute("""
                SELECT curriculum_topic_id
                FROM curriculum_topics
                WHERE curriculum_subject_id = ? AND module_number = ?
                  AND topic_name = ?
            """, (curriculum_subject_id, module_number, topic_name))
            topic_row = cursor.fetchone()
            if topic_row:
                curriculum_topic_id = topic_row[0]
                cursor.execute("""
                    UPDATE curriculum_topics
                    SET difficulty = ?, estimated_duration_minutes = 60
                    WHERE curriculum_topic_id = ?
                """, (difficulty, curriculum_topic_id))
            else:
                cursor.execute("""
                    INSERT INTO curriculum_topics (
                        curriculum_subject_id, module_number, topic_name,
                        difficulty, estimated_duration_minutes
                    )
                    VALUES (?, ?, ?, ?, 60)
                """, (
                    curriculum_subject_id,
                    module_number,
                    topic_name,
                    difficulty
                ))
                curriculum_topic_id = cursor.lastrowid
            for subtopic in subtopics:
                cursor.execute("""
                    SELECT subtopic_id
                    FROM curriculum_subtopics
                    WHERE curriculum_topic_id = ? AND subtopic_name = ?
                """, (curriculum_topic_id, subtopic))
                if cursor.fetchone() is None:
                    cursor.execute("""
                        INSERT INTO curriculum_subtopics (
                            curriculum_topic_id, subtopic_name, difficulty,
                            estimated_duration_minutes
                        )
                        VALUES (?, ?, ?, 30)
                    """, (curriculum_topic_id, subtopic, difficulty))

    connection.commit()
    return {
        "papers": len(GATE_PAPERS),
        "subjects": len(CS_SYLLABUS),
        "paper_id": cs_paper_id,
    }
