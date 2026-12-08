from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# PHL120 - Engineering Physics Lab
# KTU B.Tech 2019 Scheme - CSE
#
# The official syllabus specifies 16 experiments.
# Minimum 8 experiments should be completed.
#
# Experiment preparation headings are organized for our
# learning platform. They are not additional official experiments.

experiments = [
    (
        "CRO - Measurement of frequency and amplitude of waveforms",
        [
            "Objective",
            "Principle of CRO",
            "CRO controls and components",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Frequency calculation",
            "Amplitude calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Measurement of strain using strain gauge and Wheatstone bridge",
        [
            "Objective",
            "Principle of strain gauge",
            "Wheatstone bridge principle",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Strain calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "LCR circuit - Forced and damped harmonic oscillations",
        [
            "Objective",
            "LCR circuit components",
            "Principle of forced oscillations",
            "Principle of damped harmonic oscillations",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Analysis of resonance",
            "Result and viva preparation"
        ]
    ),
    (
        "Melde's string apparatus - Frequency measurement in transverse and longitudinal modes",
        [
            "Objective",
            "Principle of Melde's experiment",
            "Transverse mode",
            "Longitudinal mode",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Frequency calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Wavelength measurement of monochromatic light using Newton's rings",
        [
            "Objective",
            "Principle of Newton's rings",
            "Experimental arrangement",
            "Formation of Newton's rings",
            "Procedure",
            "Observation and data recording",
            "Wavelength calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Determination of diameter of thin wire or paper thickness using air wedge method",
        [
            "Objective",
            "Principle of air wedge",
            "Formation of interference fringes",
            "Experimental arrangement",
            "Procedure",
            "Observation and data recording",
            "Thickness calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Wavelength measurement using a millimetre scale as a grating",
        [
            "Objective",
            "Principle of diffraction grating",
            "Millimetre scale arrangement",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Wavelength calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Measurement of wavelength of a light source using grating",
        [
            "Objective",
            "Principle of diffraction grating",
            "Experimental arrangement",
            "Procedure",
            "Observation and data recording",
            "Grating equation",
            "Wavelength calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Determination of dispersive power and resolving power of a plane transmission grating",
        [
            "Objective",
            "Principle of plane transmission grating",
            "Dispersive power",
            "Resolving power",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Calculation of dispersive power",
            "Calculation of resolving power",
            "Result and viva preparation"
        ]
    ),
    (
        "Determination of particle size of lycopodium powder",
        [
            "Objective",
            "Principle of the experiment",
            "Experimental arrangement",
            "Procedure",
            "Observation and data recording",
            "Particle size calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Wavelength measurement of He-Ne laser or standard laser using diffraction grating",
        [
            "Objective",
            "Principle of laser diffraction",
            "Properties of laser light",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Wavelength calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Numerical aperture measurement and study of losses in optical fibre cable",
        [
            "Objective",
            "Principle of optical fibre",
            "Numerical aperture",
            "Acceptance angle",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Numerical aperture calculation",
            "Study of optical fibre losses",
            "Result and viva preparation"
        ]
    ),
    (
        "I-V characteristics of solar cell",
        [
            "Objective",
            "Principle of solar cell",
            "Construction of solar cell",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "I-V characteristic curve",
            "Result and viva preparation"
        ]
    ),
    (
        "LED characteristics",
        [
            "Objective",
            "Principle of LED",
            "Construction of LED",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "I-V characteristic curve",
            "Result and viva preparation"
        ]
    ),
    (
        "Ultrasonic diffractometer - Wavelength and velocity measurement in a liquid",
        [
            "Objective",
            "Principle of ultrasonic diffraction",
            "Ultrasonic diffractometer",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Wavelength calculation",
            "Velocity calculation",
            "Result and viva preparation"
        ]
    ),
    (
        "Deflection magnetometer - Moment of a magnet - Tan A position",
        [
            "Objective",
            "Principle of deflection magnetometer",
            "Magnetic moment",
            "Tan A position",
            "Experimental setup",
            "Procedure",
            "Observation and data recording",
            "Magnetic moment calculation",
            "Result and viva preparation"
        ]
    )
]

try:
    # Find PHL120 for KTU 2019 CSE Semester 1

    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'PHL120'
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
            "PHL120 not found in KTU 2019 CSE Semester 1 curriculum."
        )

    subject_id = subject[0]

    total_subtopics = 0

    for experiment_number, (experiment_name, subtopics) in enumerate(
        experiments, start=1
    ):

        print(f"\nExperiment {experiment_number}: {experiment_name}")

        # The existing schema requires a module_number.
        # All experiments are stored under one laboratory container.

        cursor.execute("""
            SELECT curriculum_topic_id
            FROM curriculum_topics
            WHERE curriculum_subject_id = ?
              AND module_number = 1
              AND topic_name = ?
        """, (subject_id, experiment_name))

        existing = cursor.fetchone()

        if existing:
            topic_id = existing[0]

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
                VALUES (?, 1, ?, 3, 120)
            """, (subject_id, experiment_name))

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

            total_subtopics += 1

        print("  Added/verified:", len(subtopics), "learning sections")

    connection.commit()

    print("\n========== PHL120 IMPORT SUMMARY ==========")
    print("Experiments in syllabus:", len(experiments))
    print("Learning sections processed:", total_subtopics)

    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_topics
        WHERE curriculum_subject_id = ?
    """, (subject_id,))

    print("Experiments stored:", cursor.fetchone()[0])

    cursor.execute("""
        SELECT COUNT(*)
        FROM curriculum_subtopics cs
        JOIN curriculum_topics ct
          ON cs.curriculum_topic_id = ct.curriculum_topic_id
        WHERE ct.curriculum_subject_id = ?
    """, (subject_id,))

    print("Learning sections stored:", cursor.fetchone()[0])

    print("\nMinimum experiments required by syllabus: 8")

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()