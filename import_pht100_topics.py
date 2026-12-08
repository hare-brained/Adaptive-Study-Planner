from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# PHT100 - Engineering Physics A
# KTU B.Tech 2019 Scheme - CSE
#
# Official module and topic structure is based on the KTU syllabus.
# Subtopics are organized breakdowns for the learning platform.

syllabus = {
    1: {
        "name": "Oscillations and Waves",
        "topics": [
            (
                "Harmonic oscillations and damped harmonic motion",
                120,
                [
                    "Harmonic oscillations",
                    "Differential equation of damped harmonic motion",
                    "Solution of damped harmonic motion",
                    "Overdamped motion",
                    "Critically damped motion",
                    "Underdamped motion",
                    "Quality factor and its expression"
                ]
            ),
            (
                "Forced oscillations and amplitude resonance",
                180,
                [
                    "Forced oscillations",
                    "Differential equation of forced oscillations",
                    "Amplitude of forced oscillations",
                    "Phase of forced oscillations",
                    "Amplitude resonance",
                    "Expression for resonant frequency",
                    "Quality factor",
                    "Sharpness of resonance",
                    "Electrical analogy of mechanical oscillators"
                ]
            ),
            (
                "Wave motion and wave equations",
                120,
                [
                    "Wave motion",
                    "One-dimensional wave equation",
                    "Solution of one-dimensional wave equation",
                    "Three-dimensional wave equation",
                    "Solution of three-dimensional wave equation"
                ]
            ),
            (
                "Transverse and longitudinal waves and vibrations in stretched strings",
                120,
                [
                    "Transverse waves",
                    "Longitudinal waves",
                    "Differences between transverse and longitudinal waves",
                    "Transverse vibration in a stretched string",
                    "Laws of transverse vibration"
                ]
            )
        ]
    },

    2: {
        "name": "Wave Optics",
        "topics": [
            (
                "Interference of light and thin films",
                120,
                [
                    "Interference of light",
                    "Principle of superposition of waves",
                    "Theory of thin films",
                    "Cosine law for reflected system",
                    "Constructive interference",
                    "Destructive interference"
                ]
            ),
            (
                "Wedge-shaped films, Newton's rings and antireflection coatings",
                240,
                [
                    "Interference due to wedge-shaped films",
                    "Determination of thickness using wedge-shaped films",
                    "Testing optical planeness",
                    "Newton's rings",
                    "Measurement of wavelength using Newton's rings",
                    "Measurement of refractive index",
                    "Antireflection coatings"
                ]
            ),
            (
                "Diffraction of light and diffraction grating",
                120,
                [
                    "Diffraction of light",
                    "Fresnel diffraction",
                    "Fraunhofer diffraction",
                    "Diffraction grating",
                    "Grating equation"
                ]
            ),
            (
                "Rayleigh criterion and resolving and dispersive power",
                60,
                [
                    "Rayleigh criterion",
                    "Limit of resolution",
                    "Resolving power of a grating",
                    "Dispersive power of a grating"
                ]
            )
        ]
    },

    3: {
        "name": "Quantum Mechanics and Nanotechnology",
        "topics": [
            (
                "Introduction to quantum mechanics and uncertainty principle",
                120,
                [
                    "Need for quantum mechanics",
                    "Wave nature of particles",
                    "Uncertainty principle",
                    "Absence of electrons inside a nucleus",
                    "Natural line broadening mechanism"
                ]
            ),
            (
                "Schrodinger wave equations and particle in a one-dimensional box",
                240,
                [
                    "Time-dependent Schrodinger equation",
                    "Time-independent Schrodinger equation",
                    "Physical meaning of wave function",
                    "Particle in a one-dimensional box",
                    "Normalised wave function",
                    "Energy eigenvalues",
                    "Quantum mechanical tunnelling"
                ]
            ),
            (
                "Nanoscience, nanotechnology and quantum confinement",
                120,
                [
                    "Introduction to nanoscience",
                    "Introduction to nanotechnology",
                    "Surface-to-volume ratio of nanomaterials",
                    "Quantum confinement in one dimension",
                    "Quantum confinement in two dimensions",
                    "Quantum confinement in three dimensions",
                    "Nanosheets",
                    "Nanowires",
                    "Quantum dots"
                ]
            ),
            (
                "Properties and applications of nanomaterials",
                60,
                [
                    "Mechanical properties of nanomaterials",
                    "Electrical properties of nanomaterials",
                    "Optical properties of nanomaterials",
                    "Applications of nanotechnology"
                ]
            )
        ]
    },

    4: {
        "name": "Magnetism and Electromagnetic Theory",
        "topics": [
            (
                "Magnetic field, magnetic flux density and electromagnetic laws",
                120,
                [
                    "Magnetic field",
                    "Magnetic flux density",
                    "Gauss's law for magnetic flux density",
                    "Ampere's circuital law",
                    "Faraday's law of electromagnetic induction"
                ]
            ),
            (
                "Magnetic permeability, susceptibility and classification of magnetic materials",
                60,
                [
                    "Magnetic permeability",
                    "Magnetic susceptibility",
                    "Diamagnetic materials",
                    "Paramagnetic materials",
                    "Ferromagnetic materials"
                ]
            ),
            (
                "Vector calculus and integral theorems",
                120,
                [
                    "Fundamentals of vector calculus",
                    "Gradient and its physical significance",
                    "Divergence and its physical significance",
                    "Curl and its physical significance",
                    "Line integrals",
                    "Surface integrals",
                    "Volume integrals",
                    "Gauss divergence theorem",
                    "Stokes' theorem"
                ]
            ),
            (
                "Maxwell's equations and electromagnetic waves",
                240,
                [
                    "Equation of continuity",
                    "Maxwell's equations in vacuum",
                    "Displacement current",
                    "Conduction current",
                    "Electromagnetic waves",
                    "Velocity of electromagnetic waves in free space",
                    "Flow of electromagnetic energy",
                    "Poynting's vector"
                ]
            )
        ]
    },

    5: {
        "name": "Superconductivity and Photonics",
        "topics": [
            (
                "Superconducting phenomena and types of superconductors",
                120,
                [
                    "Superconducting phenomena",
                    "Meissner effect",
                    "Perfect diamagnetism",
                    "Type I superconductors",
                    "Type II superconductors"
                ]
            ),
            (
                "BCS theory, high-temperature superconductors and applications",
                120,
                [
                    "BCS theory",
                    "High-temperature superconductors",
                    "Applications of superconductivity"
                ]
            ),
            (
                "Photonics and photonic devices",
                120,
                [
                    "Introduction to photonics",
                    "Photonic devices",
                    "Light emitting diode",
                    "Junction photodiode",
                                       "PIN photodiode",
                    "Solar cells",
                    "I-V characteristics of solar cells"
                ]
            ),
            (
                "Optical fibres, communication systems and fibre optic sensors",
                180,
                [
                    "Principle of propagation of light in optical fibres",
                    "Step-index fibres",
                    "Graded-index fibres",
                    "Numerical aperture",
                    "Derivation of numerical aperture",
                    "Fibre optic communication system",
                    "Industrial applications of optical fibres",
                    "Medical applications of optical fibres",
                    "Technological applications of optical fibres",
                    "Intensity-modulated fibre optic sensors",
                    "Phase-modulated fibre optic sensors"
                ]
            )
        ]
    }
}
try:
    # Find PHT100 curriculum subject
    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'PHT100'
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
        raise Exception("PHT100 not found in curriculum database.")

    subject_id = subject[0]

    total_topics = 0
    total_subtopics = 0

    for module_number, module_data in syllabus.items():

        print(f"\nModule {module_number}: {module_data['name']}")

        for topic_name, duration, subtopics in module_data["topics"]:

            cursor.execute("""
                SELECT curriculum_topic_id
                FROM curriculum_topics
                WHERE curriculum_subject_id = ?
                  AND module_number = ?
                  AND topic_name = ?
            """, (subject_id, module_number, topic_name))

            existing = cursor.fetchone()

            if existing:
                topic_id = existing[0]

                cursor.execute("""
                    UPDATE curriculum_topics
                    SET estimated_duration_minutes = ?
                    WHERE curriculum_topic_id = ?
                """, (duration, topic_id))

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
                    VALUES (?, ?, ?, 3, ?)
                """, (subject_id, module_number, topic_name, duration))

                topic_id = cursor.lastrowid

            total_topics += 1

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

            print("  Added/verified:", topic_name)

    connection.commit()

    print("\n========== PHT100 IMPORT SUMMARY ==========")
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