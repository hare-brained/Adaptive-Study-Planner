from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# EST100 - Engineering Mechanics
# KTU B.Tech 2019 Scheme - CSE
#
# Module contents follow the KTU course handbook.
# Smaller subtopics are organized for the adaptive learning platform.

syllabus = {
    1: {
        "name": "Statics and Concurrent Coplanar Forces",
        "topics": [
            (
                "Introduction to Engineering Mechanics and basic principles of Statics",
                [
                    "Introduction to Engineering Mechanics",
                    "Statics",
                    "Basic principles of Statics",
                    "Parallelogram law",
                    "Equilibrium law",
                    "Principle of superposition",
                    "Principle of transmissibility",
                    "Law of action and reaction",
                    "Free body diagrams"
                ]
            ),
            (
                "Concurrent coplanar forces",
                [
                    "Composition of forces",
                    "Resolution of forces",
                    "Resultant of forces",
                    "Equilibrium equations",
                    "Methods of projections",
                    "Methods of moments",
                    "Varignon's theorem of moments"
                ]
            )
        ]
    },

    2: {
        "name": "Friction and General Coplanar Force Systems",
        "topics": [
            (
                "Friction and analysis of bodies",
                [
                    "Sliding friction",
                    "Coulomb's laws of friction",
                    "Analysis of single bodies",
                    "Wedge analysis",
                    "Ladder analysis",
                    "Analysis of connected bodies"
                ]
            ),
            (
                "Parallel coplanar forces and couples",
                [
                    "Parallel coplanar forces",
                    "Couple",
                    "Resultant of parallel forces",
                    "Centre of parallel forces",
                    "Equilibrium of parallel forces",
                    "Simple beams subject to concentrated vertical loads"
                ]
            ),
            (
                "General coplanar force system",
                [
                    "General coplanar force system",
                    "Resultant of a general coplanar force system",
                    "Equilibrium equations for general coplanar force systems"
                ]
            )
        ]
    },

    3: {
        "name": "Centroid, Moment of Inertia and Forces in Space",
        "topics": [
            (
                "Centroid and moment of inertia",
                [
                    "Centroid of composite areas",
                    "Moment of inertia",
                    "Parallel axis theorem",
                    "Perpendicular axis theorem",
                    "Polar moment of inertia",
                    "Radius of gyration",
                    "Mass moment of inertia of a ring",
                    "Mass moment of inertia of a cylinder",
                    "Mass moment of inertia of a disc"
                ]
            ),
            (
                "Pappus-Guldinus theorem and forces in space",
                [
                    "Pappus-Guldinus theorem (demonstration only)",
                    "Forces in space",
                    "Vectorial representation of forces",
                    "Vectorial representation of moments",
                    "Vectorial representation of couples",
                    "Resultant and equilibrium equations",
                    "Concurrent forces in space (simple problems only)"
                ]
            )
        ]
    },

    4: {
        "name": "Dynamics - Rectilinear and Curvilinear Translation",
        "topics": [
            (
                "Rectilinear translation",
                [
                    "Dynamics",
                    "Rectilinear translation",
                    "Equations of kinematics (review)",
                    "Kinetics",
                    "Equation of motion",
                    "D'Alembert's principle",
                    "Motion on horizontal surfaces",
                    "Motion on inclined surfaces",
                    "Motion of connected bodies",
                    "Impulse-momentum equation (concepts only)",
                    "Work-energy equation (concepts only)"
                ]
            ),
            (
                "Curvilinear translation",
                [
                    "Curvilinear translation",
                    "Equations of kinematics",
                    "Projectile motion (review)",
                    "Kinetics",
                    "Equation of motion",
                    "Moment of momentum (concepts only)",
                    "Work-energy equation (concepts only)"
                ]
            )
        ]
    },

    5: {
        "name": "Rotation, Plane Motion and Simple Harmonic Motion",
        "topics": [
            (
                "Rotation of rigid bodies",
                [
                    "Kinematics of rotation",
                    "Equation of motion for a rigid body rotating about a fixed axis",
                    "Rotation under a constant moment"
                ]
            ),
            (
                "Plane motion of rigid bodies",
                [
                    "Plane motion of a rigid body",
                    "Instantaneous centre of rotation (concept only)"
                ]
            ),
            (
                "Simple harmonic motion and free vibration",
                [
                    "Simple harmonic motion",
                    "Free vibration",
                    "Degree of freedom",
                    "Undamped free vibration of a spring-mass system",
                    "Effect of damping (concept only)"
                ]
            )
        ]
    }
}

try:
    # Find the KTU 2019 CSE curriculum subject EST100
    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'EST100'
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
            "EST100 not found in KTU 2019 CSE Semester 1 curriculum."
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

            # Check whether the topic already exists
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

    print("\n========== EST100 IMPORT SUMMARY ==========")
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