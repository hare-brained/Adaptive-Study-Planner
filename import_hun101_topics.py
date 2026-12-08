from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# HUN101 - Life Skills
# KTU B.Tech 2019 Scheme - CSE
#
# Five modules follow the detailed KTU syllabus.
# Subtopics are organized for the adaptive learning platform.

syllabus = {
    1: {
        "name": "Overview of Life Skills",
        "topics": [
            (
                "Meaning and significance of life skills",
                [
                    "Meaning of life skills",
                    "Significance of life skills",
                    "Importance of life skills in personal life",
                    "Importance of life skills in professional life"
                ]
            ),
            (
                "Life skills identified by WHO",
                [
                    "Self-awareness",
                    "Empathy",
                    "Critical thinking",
                    "Creative thinking",
                    "Decision making",
                    "Problem solving",
                    "Effective communication",
                    "Interpersonal relationships",
                    "Coping with stress",
                    "Coping with emotions"
                ]
            ),
            (
                "Life skills for professionals",
                [
                    "Positive thinking",
                    "Right attitude",
                    "Attention to detail",
                    "Having the big picture",
                    "Learning skills",
                    "Research skills",
                    "Perseverance",
                    "Setting goals and achieving them",
                    "Helping others"
                ]
            ),
            (
                "Personality development and motivation",
                [
                    "Leadership",
                    "Motivation",
                    "Self-motivation",
                    "Motivating others",
                    "Personality development",
                    "Intelligence Quotient (IQ)",
                    "Emotional Quotient (EQ)",
                    "Spiritual Quotient (SQ)"
                ]
            )
        ]
    },

    2: {
        "name": "Self-awareness, Stress Management and Human Values",
        "topics": [
            (
                "Self-awareness",
                [
                    "Definition of self-awareness",
                    "Need for self-awareness",
                    "Tools and techniques of self-awareness",
                    "Questionnaires",
                    "Journaling",
                    "Reflective questions",
                    "Meditation",
                    "Mindfulness",
                    "Psychometric tests",
                    "Feedback"
                ]
            ),
            (
                "Stress management",
                [
                    "Meaning of stress",
                    "Reasons for stress",
                    "Effects of stress",
                    "Identifying stress",
                    "Stress diaries",
                    "Four A's of stress management",
                    "Stress management techniques",
                    "Action-oriented approach",
                    "Emotion-oriented approach",
                    "Acceptance-oriented approach",
                    "Resilience",
                    "Gratitude training"
                ]
            ),
            (
                "Coping with emotions",
                [
                    "Identifying emotions",
                    "Managing emotions",
                    "Harmful ways of dealing with emotions",
                    "PATH method",
                    "Relaxation techniques"
                ]
            ),
            (
                "Morals, values and ethics",
                [
                    "Integrity",
                    "Civic virtue",
                    "Respect for others",
                    "Living peacefully",
                    "Caring and sharing",
                    "Honesty",
                    "Courage",
                    "Valuing time",
                    "Time management",
                    "Cooperation",
                    "Commitment",
                    "Empathy",
                    "Self-confidence",
                    "Character",
                    "Spirituality",
                    "Avoiding procrastination",
                    "Sense of engineering ethics"
                ]
            )
        ]
    },

    3: {
        "name": "21st Century Skills",
        "topics": [
            (
                "Creativity and critical thinking",
                [
                    "Creativity",
                    "Critical thinking",
                    "Need for creativity in the 21st century",
                    "Imagination",
                    "Intuition",
                    "Experience",
                    "Sources of creativity",
                    "Lateral thinking",
                    "Myths of creativity",
                    "Critical thinking versus creative thinking",
                    "Functions of left brain and right brain",
                    "Convergent thinking",
                    "Divergent thinking",
                    "Critical reading",
                    "Multiple intelligence"
                ]
            ),
            (
                "Problem-solving and decision-making",
                [
                    "Problem-solving techniques",
                    "Six Thinking Hats",
                    "Mind mapping",
                    "Forced connections",
                    "Analytical thinking",
                    "Numeric reasoning",
                    "Symbolic reasoning",
                    "Graphic reasoning",
                    "Scientific temperament",
                    "Logical thinking",
                    "Decision-making techniques"
                ]
            )
        ]
    },

    4: {
        "name": "Group and Team Dynamics",
        "topics": [
            (
                "Introduction to groups and group dynamics",
                [
                    "Introduction to groups",
                    "Group composition",
                    "Group formation",
                    "Group cycle",
                    "Group thinking",
                    "Clarifying expectations",
                    "Problem solving in groups",
                    "Consensus building",
                    "Group dynamics techniques"
                ]
            ),
            (
                "Team dynamics and performance management",
                [
                    "Difference between group and team",
                    "Team dynamics",
                    "Virtual teams",
                    "Managing team performance",
                    "Managing conflicts",
                    "Intrapreneurship"
                ]
            )
        ]
    },

    5: {
        "name": "Leadership",
        "topics": [
            (
                "Leadership framework and development",
                [
                    "Leadership framework",
                    "Entrepreneurial leadership",
                    "Moral leadership",
                    "Vision",
                    "Cultural dimensions",
                    "Growing as a leader",
                    "Turnaround leadership",
                    "Managing diverse stakeholders",
                    "Crisis management"
                ]
            ),
            (
                "Types, traits and styles of leadership",
                [
                    "Types of leadership",
                    "Leadership traits",
                    "Leadership styles",
                    "VUCA leadership",
                    "Levels of leadership",
                    "Transactional leadership",
                    "Transformational leadership",
                    "Leadership Grid",
                    "Characteristics of effective leaders"
                ]
            )
        ]
    }
}

try:
    # Find HUN101 in KTU 2019 CSE Semester 1

    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'HUN101'
          AND semester = 1
          AND scheme_id = (
              SELECT scheme_id
              FROM curriculum_schemes
              WHERE scheme_name = 'KTU 2019 Scheme'
          )
          AND department_id = (
              SELECT department_id
              FROM departments
              WHERE department_code = 'CSE'
          )
    """)

    subject = cursor.fetchone()

    if not subject:
        raise Exception(
            "HUN101 not found in KTU 2019 CSE Semester 1 curriculum."
        )

    subject_id = subject[0]

    total_topics = 0
    total_subtopics = 0

    for module_number, module_data in syllabus.items():

        print(
            f"\nModule {module_number}: "
            f"{module_data['name']}"
        )

        for topic_name, subtopics in module_data["topics"]:

            cursor.execute("""
                SELECT curriculum_topic_id
                FROM curriculum_topics
                WHERE curriculum_subject_id = ?
                  AND module_number = ?
                  AND topic_name = ?
            """, (
                subject_id,
                module_number,
                topic_name
            ))

            existing_topic = cursor.fetchone()

            if existing_topic:
                topic_id = existing_topic[0]

            else:
                cursor.execute("""
                    INSERT INTO curriculum_topics
                    (
                        curriculum_subject_id,
                        module_number,
                        topic_name,
                        difficulty,
                        estimated_duration_minutes
                    )
                    VALUES (?, ?, ?, 3, 60)
                """, (
                    subject_id,
                    module_number,
                    topic_name
                ))

                topic_id = cursor.lastrowid

            total_topics += 1

            for subtopic_name in subtopics:

                cursor.execute("""
                    SELECT subtopic_id
                    FROM curriculum_subtopics
                    WHERE curriculum_topic_id = ?
                      AND subtopic_name = ?
                """, (
                    topic_id,
                    subtopic_name
                ))

                existing_subtopic = cursor.fetchone()

                if not existing_subtopic:

                    cursor.execute("""
                        INSERT INTO curriculum_subtopics
                        (
                            curriculum_topic_id,
                            subtopic_name,
                            difficulty,
                            estimated_duration_minutes
                        )
                        VALUES (?, ?, 3, 30)
                    """, (
                        topic_id,
                        subtopic_name
                    ))

                total_subtopics += 1

            print("  Added/verified:", topic_name)

    connection.commit()

    print("\n========== HUN101 IMPORT SUMMARY ==========")
    print("Modules:", len(syllabus))
    print("Topics processed:", total_topics)
    print("Subtopics processed:", total_subtopics)

    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_topics
        WHERE curriculum_subject_id = ?
    """, (subject_id,))

    print("Topics stored:", cursor.fetchone()[0])

    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_subtopics cs
        JOIN curriculum_topics ct
          ON cs.curriculum_topic_id = ct.curriculum_topic_id
        WHERE ct.curriculum_subject_id = ?
    """, (subject_id,))

    print("Subtopics stored:", cursor.fetchone()[0])

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()