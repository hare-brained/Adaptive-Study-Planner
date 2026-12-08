from database.db import get_connection

EXPECTED = {
    "MAT101": (18, 67),
    "PHT100": (20, 126),
    "EST100": (12, 75),
    "EST120": (28, 149),
    "HUN101": (14, 134),
    "PHL120": (16, 136),
    "ESL120": (16, 85),
}

connection = get_connection()
cursor = connection.cursor()

try:
    print("\n========== SEMESTER 1 CURRICULUM VERIFICATION ==========\n")

    cursor.execute("""
        SELECT scheme_id
        FROM curriculum_schemes
        WHERE scheme_name = 'KTU 2019 Scheme'
    """)
    scheme = cursor.fetchone()

    cursor.execute("""
        SELECT department_id
        FROM departments
        WHERE department_code = 'CSE'
    """)
    department = cursor.fetchone()

    if not scheme or not department:
        raise Exception("KTU 2019 Scheme or CSE department not found.")

    scheme_id = scheme[0]
    department_id = department[0]

    cursor.execute("""
        SELECT
            cs.subject_code,
            cs.subject_name,
            cs.semester,
            cs.credits,
            cs.course_category,
            COUNT(DISTINCT ct.curriculum_topic_id) AS topic_count,
            COUNT(DISTINCT csub.subtopic_id) AS subtopic_count
        FROM curriculum_subjects cs
        LEFT JOIN curriculum_topics ct
            ON cs.curriculum_subject_id = ct.curriculum_subject_id
        LEFT JOIN curriculum_subtopics csub
            ON ct.curriculum_topic_id = csub.curriculum_topic_id
        WHERE cs.scheme_id = ?
          AND cs.department_id = ?
          AND cs.semester = 1
        GROUP BY cs.curriculum_subject_id
        ORDER BY cs.slot_code
    """, (scheme_id, department_id))

    records = cursor.fetchall()

    print(f"{'CODE':<10} {'TOPICS':<10} {'SUBTOPICS':<12} STATUS")
    print("-" * 55)

    total_topics = 0
    total_subtopics = 0
    all_correct = True
    found_codes = set()

    for row in records:
        code, name, semester, credits, category, topics, subtopics = row

        found_codes.add(code)
        total_topics += topics
        total_subtopics += subtopics

        expected = EXPECTED.get(code)

        if expected and (topics, subtopics) == expected:
            status = "PASS"
        else:
            status = "CHECK"
            all_correct = False

        print(
            f"{code:<10} {topics:<10} "
            f"{subtopics:<12} {status}"
        )

        if semester != 1:
            all_correct = False
            print(f"  ERROR: {code} has semester {semester}")

    missing = set(EXPECTED.keys()) - found_codes
    unexpected = found_codes - set(EXPECTED.keys())

    print("\n---------------- SUMMARY ----------------")
    print("Subjects found:", len(records))
    print("Expected subjects:", len(EXPECTED))
    print("Total topics:", total_topics)
    print("Total subtopics:", total_subtopics)

    if missing:
        all_correct = False
        print("Missing subjects:", ", ".join(sorted(missing)))

    if unexpected:
        all_correct = False
        print("Unexpected subjects:", ", ".join(sorted(unexpected)))

    if len(records) != len(EXPECTED):
        all_correct = False

    print("\nFINAL RESULT:")
    if all_correct:
        print("SUCCESS: All expected Semester 1 records match.")
    else:
        print("CHECK REQUIRED: Some records differ from expectations.")

except Exception as error:
    print("Verification failed:", error)

finally:
    connection.close()