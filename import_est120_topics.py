from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# EST120 - Basics of Civil and Mechanical Engineering
# KTU B.Tech 2019 Scheme
#
# Six modules as specified in the detailed syllabus.
# Subtopics are structured breakdowns for the learning platform.

syllabus = {
    1: {
        "name": "Introduction to Civil Engineering and Buildings",
        "topics": [
            ("Introduction and relevance of Civil Engineering", [
                "Relevance of Civil Engineering in infrastructure development",
                "Responsibility of engineers in ensuring built-environment safety",
                "Transportation Engineering",
                "Structural Engineering",
                "Geotechnical Engineering",
                "Water Resources Engineering",
                "Environmental Engineering"
            ]),
            ("Introduction to buildings", [
                "Types of buildings",
                "Selection of site for buildings",
                "Components of a residential building",
                "Functions of building components"
            ]),
            ("Building rules and regulations", [
                "National Building Code (NBC)",
                "Kerala Building Rules (KBR)",
                "Coastal Regulation Zone (CRZ) norms"
            ]),
            ("Building area measurements", [
                "Plinth area",
                "Built-up area",
                "Floor area",
                "Carpet area",
                "Floor Area Ratio (FAR) as per KBR"
            ])
        ]
    },

    2: {
        "name": "Surveying and Construction Materials",
        "topics": [
            ("Surveying", [
                "Importance of surveying",
                "Objectives of surveying",
                "Principles of surveying"
            ]),
            ("Conventional construction materials", [
                "Types of building materials",
                "Properties and uses of bricks",
                "Properties and uses of stones",
                "Types and uses of cement",
                "Properties and uses of sand",
                "Types and uses of timber"
            ]),
            ("Cement concrete", [
                "Constituent materials of cement concrete",
                "Properties of cement concrete",
                "Types of cement concrete"
            ]),
            ("Steel in construction", [
                "Types of steel sections",
                "Steel reinforcements",
                "Types and uses of steel sections",
                "Types and uses of steel reinforcement"
            ]),
            ("Modern construction materials", [
                "Architectural glass",
                "Ceramics",
                "Plastics",
                "Composite materials",
                "Thermal insulating materials",
                "Acoustic insulating materials",
                "Decorative panels",
                "Waterproofing materials",
                "Modern uses of gypsum",
                "Prefabricated building components"
            ])
        ]
    },

    3: {
        "name": "Building Construction and Green Buildings",
        "topics": [
            ("Foundations and soil bearing capacity", [
                "Definition of bearing capacity of soil",
                "Functions of foundations",
                "Shallow foundations",
                "Deep foundations"
            ]),
            ("Structural systems", [
                "Load-bearing structures",
                "Framed structures"
            ]),
            ("Brick masonry", [
                "Header bond",
                "Stretcher bond",
                "English bond",
                "Flemish bond",
                "Random rubble masonry"
            ]),
            ("Roofs and floors", [
                "Functions of roofs",
                "Types of roofs",
                "Functions of floors",
                "Types of floors",
                "Flooring materials"
            ]),
            ("Basic infrastructure services", [
                "Mechanical, Electrical and Plumbing (MEP)",
                "Heating, Ventilation and Air Conditioning (HVAC)",
                "Elevators",
                "Escalators",
                "Ramps",
                "Civil engineering aspects of infrastructure services",
                "Fire safety for buildings"
            ]),
            ("Green buildings", [
                "Materials used in green buildings",
                "Energy systems in green buildings",
                "Water management",
                "Environmental aspects of green buildings"
            ])
        ]
    },

    4: {
        "name": "Thermodynamic Cycles and Internal Combustion Engines",
        "topics": [
            ("Thermodynamic cycles", [
                "Carnot cycle",
                "Otto cycle",
                "Diesel cycle",
                "Efficiency of Carnot cycle",
                "Efficiency of Otto cycle",
                "Efficiency of Diesel cycle",
                "Heat added",
                "Heat rejected",
                "Network",
                "Efficiency calculation problems"
            ]),
            ("Classification and parts of IC engines", [
                "Compression Ignition (CI) engines",
                "Spark Ignition (SI) engines",
                "Two-stroke engines",
                "Four-stroke engines",
                "Parts of different types of IC engines"
            ]),
            ("Efficiencies and engine systems", [
                "Efficiencies of IC engines (definitions only)",
                "Air supply systems",
                "Fuel supply systems",
                "Cooling systems",
                "Lubricating systems",
                "Common Rail Direct Injection (CRDI)",
                "MPH"
            ]),
            ("Hybrid engines", [
                "Concept of hybrid engines"
            ])
        ]
    },

    5: {
        "name": "Refrigeration, Hydraulic Machines and Power Transmission",
        "topics": [
            ("Refrigeration and air conditioning", [
                "Unit of refrigeration",
                "Reversed Carnot cycle",
                "Coefficient of Performance (COP)",
                "Vapour compression refrigeration cycle",
                "Working of vapour compression cycle",
                "Dry bulb temperature",
                "Wet bulb temperature",
                "Dew point temperature",
                "Specific humidity",
                "Relative humidity",
                "Cooling and dehumidification",
                "Layout of unit air conditioners",
                "Layout of central air conditioners"
            ]),
            ("Pumps", [
                "Working of reciprocating pump",
                "Working of centrifugal pump",
                "Sketches of pumps",
                "Overall efficiency",
                "Input power calculation",
                "Output power calculation"
            ]),
            ("Hydraulic turbines", [
                "Working of Pelton turbine",
                "Working of Francis turbine",
                "Working of Kaplan turbine",
                "Sketches of hydraulic turbines",
                "Overall efficiency",
                "Input power calculation",
                "Output power calculation"
            ]),
            ("Power transmission elements", [
                "Belt drives",
                "Chain drives",
                "Gear drives",
                "Gear trains",
                "Single plate clutches"
            ])
        ]
    },

    6: {
        "name": "Manufacturing Processes and Machining",
        "topics": [
            ("Basic manufacturing processes", [
                "Sand casting",
                "Forging",
                "Rolling",
                "Extrusion",
                "Applications of manufacturing processes"
            ]),
            ("Metal joining processes", [
                "Types of welding",
                "Arc welding",
                "Soldering",
                "Brazing",
                "Applications of metal joining processes"
            ]),
            ("Basic machining operations", [
                "Turning",
                "Drilling",
                "Milling",
                "Grinding"
            ]),
            ("Machine tools", [
                "Lathe machine",
                "Drilling machine",
                "Milling machine",
                "CNC machine",
                "Block diagrams of machine tools"
            ]),
            ("Modern manufacturing technologies", [
                "Principle of CAD",
                "Principle of CAM",
                "Rapid manufacturing",
                "Additive manufacturing"
            ])
        ]
    }
}

try:
    # Find EST120 for KTU 2019 CSE Semester 1

    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'EST120'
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
            "EST120 not found in KTU 2019 CSE Semester 1 curriculum."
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

    print("\n========== EST120 IMPORT SUMMARY ==========")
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