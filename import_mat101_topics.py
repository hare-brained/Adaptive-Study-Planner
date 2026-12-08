from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# MAT101 syllabus topics based on KTU 2019 Scheme
# Topic headings follow the official course contents and lecture schedule.

syllabus = {
    1: {
        "name": "Linear Algebra",
        "topics": [
            ("Systems of linear equations and solution by Gauss elimination", [
                "Systems of linear equations",
                "Augmented matrix representation",
                "Elementary row operations",
                "Gauss elimination method"
            ]),
            ("Row echelon form, rank and fundamental theorem for linear systems", [
                "Row echelon form",
                "Finding rank from row echelon form",
                "Homogeneous linear systems",
                "Non-homogeneous linear systems",
                "Fundamental theorem for linear systems"
            ]),
            ("Eigenvalues and eigenvectors", [
                "Characteristic equation",
                "Finding eigenvalues",
                "Finding eigenvectors"
            ]),
            ("Diagonalization, orthogonal transformation and quadratic forms", [
                "Diagonalization of matrices",
                "Orthogonal transformation",
                "Quadratic forms",
                "Canonical forms of quadratic forms"
            ])
        ]
    },

    2: {
        "name": "Multivariable Calculus - Differentiation",
        "topics": [
            ("Limits, continuity and partial derivatives of functions of two variables", [
                "Limits of functions of two variables",
                "Continuity of functions of two variables",
                "Partial derivatives"
            ]),
            ("Differentials and local linear approximations", [
                "Differentials",
                "Total differential",
                "Local linear approximations"
            ]),
            ("Chain rule and total derivative", [
                "Chain rule",
                "Total derivative",
                "Composite functions"
            ]),
            ("Maxima and minima and method of Lagrange multipliers", [
                "Relative maxima",
                "Relative minima",
                "Absolute maxima and minima on closed and bounded sets",
                "Method of Lagrange multipliers"
            ])
        ]
    },

    3: {
        "name": "Multivariable Calculus - Integration",
        "topics": [
            ("Double integrals in Cartesian coordinates", [
                "Double integrals",
                "Evaluation of double integrals",
                "Cartesian coordinates"
            ]),
            ("Change of order and change of coordinates", [
                "Reversing the order of integration",
                "Change of coordinates",
                "Cartesian to polar coordinates"
            ]),
            ("Applications of double integrals", [
                "Finding areas",
                "Finding volumes",
                "Mass of inhomogeneous laminas",
                "Centre of gravity of plane laminas"
            ]),
            ("Triple integrals", [
                "Evaluation of triple integrals",
                "Volume using triple integrals",
                "Cylindrical coordinates",
                "Spherical coordinates",
                "Applications involving spheres and cylinders"
            ])
        ]
    },

    4: {
        "name": "Sequences and Series",
        "topics": [
            ("Convergence of sequences and series, geometric and p-series", [
                "Convergence of sequences",
                "Convergence of series",
                "Geometric series",
                "p-series"
            ]),
            ("Tests of convergence", [
                "Comparison test",
                "Ratio test",
                "Root test"
            ]),
            ("Alternating series and absolute and conditional convergence", [
                "Alternating series",
                "Leibnitz test",
                "Absolute convergence",
                "Conditional convergence"
            ])
        ]
    },

    5: {
        "name": "Series Representation of Functions",
        "topics": [
            ("Taylor, binomial and standard function series", [
                "Taylor series",
                "Binomial series",
                "Series representation of exponential functions",
                "Series representation of trigonometric functions",
                "Series representation of logarithmic functions"
            ]),
            ("Fourier series and Euler formulas", [
                "Fourier series",
                "Euler formulas",
                "Convergence of Fourier series",
                "Dirichlet conditions"
            ]),
            ("Half-range series and Parseval's theorem", [
                "Half-range sine series",
                "Half-range cosine series",
                "Parseval's theorem"
            ])
        ]
    }
}

try:
    # Find MAT101 curriculum subject
    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'MAT101'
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
        raise Exception("MAT101 not found in the CSE Semester 1 curriculum.")

    subject_id = subject[0]

    for module_number, module_data in syllabus.items():

        print(f"\nModule {module_number}: {module_data['name']}")

        for topic_name, subtopics in module_data["topics"]:

            # Check whether the topic already exists
            cursor.execute("""
                SELECT curriculum_topic_id
                FROM curriculum_topics
                WHERE curriculum_subject_id = ?
                  AND module_number = ?
                  AND topic_name = ?
            """, (subject_id, module_number, topic_name))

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
                """, (subject_id, module_number, topic_name))

                topic_id = cursor.lastrowid

            for subtopic_name in subtopics:

                cursor.execute("""
                    SELECT subtopic_id
                    FROM curriculum_subtopics
                    WHERE curriculum_topic_id = ?
                      AND subtopic_name = ?
                """, (topic_id, subtopic_name))

                if not cursor.fetchone():
                    cursor.execute("""
                        INSERT INTO curriculum_subtopics
                        (
                            curriculum_topic_id,
                            subtopic_name,
                            difficulty,
                            estimated_duration_minutes
                        )
                        VALUES (?, ?, 3, 30)
                    """, (topic_id, subtopic_name))

            print(f"  Added/verified: {topic_name}")

    connection.commit()

    print("\nMAT101 curriculum topics imported successfully!")

    # Display summary
    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_topics
        WHERE curriculum_subject_id = ?
    """, (subject_id,))

    topic_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_subtopics cs
        JOIN curriculum_topics ct
          ON cs.curriculum_topic_id = ct.curriculum_topic_id
        WHERE ct.curriculum_subject_id = ?
    """, (subject_id,))

    subtopic_count = cursor.fetchone()[0]

    print("\nIMPORT SUMMARY")
    print("-------------------------")
    print("Modules:", len(syllabus))
    print("Topics:", topic_count)
    print("Subtopics:", subtopic_count)

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()