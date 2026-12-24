CURRICULUM_TOPIC_DIFFICULTY = {
    "MAT101": {
        "Systems of linear equations and solution by Gauss elimination": 3,
        "Row echelon form, rank and fundamental theorem for linear systems": 4,
        "Eigenvalues and eigenvectors": 4,
        "Diagonalization, orthogonal transformation and quadratic forms": 5,
        "Limits, continuity and partial derivatives of functions of two variables": 3,
        "Differentials and local linear approximations": 2,
        "Chain rule and total derivative": 3,
        "Maxima and minima and method of Lagrange multipliers": 5,
        "Double integrals in Cartesian coordinates": 3,
        "Change of order and change of coordinates": 4,
        "Applications of double integrals": 4,
        "Triple integrals": 5,
        "Convergence of sequences and series, geometric and p-series": 3,
        "Tests of convergence": 4,
        "Alternating series and absolute and conditional convergence": 4,
        "Taylor, binomial and standard function series": 4,
        "Fourier series and Euler formulas": 5,
        "Half-range series and Parseval's theorem": 5,
    },
    "PHT100": {
        "Harmonic oscillations and damped harmonic motion": 4,
        "Forced oscillations and amplitude resonance": 5,
        "Wave motion and wave equations": 3,
        "Transverse and longitudinal waves and vibrations in stretched strings": 3,
        "Interference of light and thin films": 3,
        "Wedge-shaped films, Newton's rings and antireflection coatings": 4,
        "Diffraction of light and diffraction grating": 4,
        "Rayleigh criterion and resolving and dispersive power": 4,
        "Introduction to quantum mechanics and uncertainty principle": 4,
        "Schrodinger wave equations and particle in a one-dimensional box": 5,
        "Nanoscience, nanotechnology and quantum confinement": 4,
        "Properties and applications of nanomaterials": 3,
        "Magnetic field, magnetic flux density and electromagnetic laws": 3,
        "Magnetic permeability, susceptibility and classification of magnetic materials": 3,
        "Vector calculus and integral theorems": 5,
        "Maxwell's equations and electromagnetic waves": 5,
        "Superconducting phenomena and types of superconductors": 3,
        "BCS theory, high-temperature superconductors and applications": 5,
        "Photonics and photonic devices": 4,
        "Optical fibres, communication systems and fibre optic sensors": 4,
    },
    "EST100": {
        "Introduction to Engineering Mechanics and basic principles of Statics": 2,
        "Concurrent coplanar forces": 3,
        "Friction and analysis of bodies": 4,
        "Parallel coplanar forces and couples": 3,
        "General coplanar force system": 4,
        "Centroid and moment of inertia": 4,
        "Pappus-Guldinus theorem and forces in space": 5,
        "Rectilinear translation": 3,
        "Curvilinear translation": 4,
        "Rotation of rigid bodies": 4,
        "Plane motion of rigid bodies": 5,
        "Simple harmonic motion and free vibration": 4,
    },
    "EST120": {
        "Introduction and relevance of Civil Engineering": 1,
        "Introduction to buildings": 1,
        "Building rules and regulations": 2,
        "Building area measurements": 2,
        "Surveying": 3,
        "Conventional construction materials": 2,
        "Cement concrete": 3,
        "Steel in construction": 2,
        "Modern construction materials": 3,
        "Foundations and soil bearing capacity": 4,
        "Structural systems": 3,
        "Brick masonry": 2,
        "Roofs and floors": 2,
        "Basic infrastructure services": 3,
        "Green buildings": 3,
        "Thermodynamic cycles": 4,
        "Classification and parts of IC engines": 3,
        "Efficiencies and engine systems": 4,
        "Hybrid engines": 3,
        "Refrigeration and air conditioning": 5,
        "Pumps": 4,
        "Hydraulic turbines": 5,
        "Power transmission elements": 4,
        "Basic manufacturing processes": 3,
        "Metal joining processes": 3,
        "Basic machining operations": 3,
        "Machine tools": 3,
        "Modern manufacturing technologies": 4,
    },
    "HUN101": {
        "Meaning and significance of life skills": 1,
        "Life skills identified by WHO": 1,
        "Life skills for professionals": 2,
        "Personality development and motivation": 2,
        "Self-awareness": 1,
        "Stress management": 2,
        "Coping with emotions": 2,
        "Morals, values and ethics": 2,
        "Creativity and critical thinking": 3,
        "Problem-solving and decision-making": 3,
        "Introduction to groups and group dynamics": 2,
        "Team dynamics and performance management": 3,
        "Leadership framework and development": 3,
        "Types, traits and styles of leadership": 2,
    },
    "ESL120": {
        "Civil Workshop - Exercise 1: Area measurement": 2,
        "Civil Workshop - Exercise 2: Measurement and building setting out": 3,
        "Civil Workshop - Exercise 3: Dumpy level": 3,
        "Civil Workshop - Exercise 4: Brick masonry": 3,
        "Civil Workshop - Exercise 5: Plumbing and rainwater harvesting": 3,
        "Mechanical Workshop - General": 1,
        "Mechanical Workshop - Carpentry": 2,
        "Mechanical Workshop - Foundry": 4,
        "Mechanical Workshop - Sheet Metal": 3,
        "Mechanical Workshop - Fitting": 3,
        "Mechanical Workshop - Plumbing": 2,
        "Mechanical Workshop - Smithy": 4,
        "Mechanical Workshop - Welding": 4,
        "Mechanical Workshop - Assembly": 3,
        "Mechanical Workshop - Machines": 3,
        "Mechanical Workshop - Modern manufacturing methods": 4,
    },
    "PHL120": {
        "CRO - Measurement of frequency and amplitude of waveforms": 2,
        "Measurement of strain using strain gauge and Wheatstone bridge": 3,
        "LCR circuit - Forced and damped harmonic oscillations": 4,
        "Melde's string apparatus - Frequency measurement in transverse and longitudinal modes": 3,
        "Wavelength measurement of monochromatic light using Newton's rings": 4,
        "Determination of diameter of thin wire or paper thickness using air wedge method": 4,
        "Wavelength measurement using a millimetre scale as a grating": 2,
        "Measurement of wavelength of a light source using grating": 3,
        "Determination of dispersive power and resolving power of a plane transmission grating": 4,
        "Determination of particle size of lycopodium powder": 3,
        "Wavelength measurement of He-Ne laser or standard laser using diffraction grating": 4,
        "Numerical aperture measurement and study of losses in optical fibre cable": 4,
        "I-V characteristics of solar cell": 3,
        "LED characteristics": 2,
        "Ultrasonic diffractometer - Wavelength and velocity measurement in a liquid": 4,
        "Deflection magnetometer - Moment of a magnet - Tan A position": 3,
    },
}


def apply_curriculum_difficulty(connection, subject_code=None):
    cursor = connection.cursor()
    subject_codes = (
        [subject_code]
        if subject_code is not None
        else list(CURRICULUM_TOPIC_DIFFICULTY)
    )
    updated_curriculum_topics = 0
    updated_student_topics = 0

    for code in subject_codes:
        difficulty_by_name = CURRICULUM_TOPIC_DIFFICULTY[code]
        cursor.execute("""
            SELECT ct.curriculum_topic_id, ct.topic_name
            FROM curriculum_topics ct
            JOIN curriculum_subjects cs
              ON cs.curriculum_subject_id = ct.curriculum_subject_id
            WHERE cs.subject_code = ?
        """, (code,))
        curriculum_topics = cursor.fetchall()
        unknown_topics = sorted({
            topic_name
            for _, topic_name in curriculum_topics
            if topic_name not in difficulty_by_name
        })
        if unknown_topics:
            raise ValueError(
                f"Difficulty ratings are missing for {code}: "
                + ", ".join(unknown_topics)
            )

        for curriculum_topic_id, topic_name in curriculum_topics:
            difficulty = difficulty_by_name[topic_name]
            cursor.execute("""
                UPDATE curriculum_topics
                SET difficulty = ?
                WHERE curriculum_topic_id = ?
            """, (difficulty, curriculum_topic_id))
            updated_curriculum_topics += cursor.rowcount

            cursor.execute("""
                UPDATE topics
                SET difficulty = ?
                WHERE curriculum_topic_id = ?
            """, (difficulty, curriculum_topic_id))
            updated_student_topics += cursor.rowcount

    return updated_curriculum_topics, updated_student_topics
