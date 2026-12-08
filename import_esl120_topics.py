from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()

# ESL120 - Civil and Mechanical Workshop
# KTU B.Tech 2019 Scheme - CSE - Semester 1
#
# The structure follows the course handbook:
# Part I: Civil Workshop - 5 exercises
# Part II: Mechanical Workshop - 11 sections
#
# Alternative models listed in the syllabus are preserved
# as choices, not treated as compulsory individual tasks.

curriculum = [
    # PART I - CIVIL WORKSHOP

    (
        "Civil Workshop - Exercise 1: Area measurement",
        [
            "Calculate the area of a built-up space",
            "Calculate the area of a small parcel of land",
            "Use standard measuring tape",
            "Use digital distance measuring devices"
        ]
    ),

    (
        "Civil Workshop - Exercise 2: Measurement and building setting out",
        [
            "Use screw gauge to measure the diameter of a steel rod",
            "Use vernier calliper to measure the thickness of a flat bar",
            "Transfer the level from one point to another using a water level",
            "Set out a one-room building using a given plan and measuring tape"
        ]
    ),

    (
        "Civil Workshop - Exercise 3: Dumpy level",
        [
            "Introduction to dumpy level",
            "Find the level difference between two points using dumpy level"
        ]
    ),

    (
        "Civil Workshop - Exercise 4: Brick masonry",
        [
            "Construct a one-and-a-half-brick-thick wall",
            "Wall dimensions: 50 cm height and 60 cm length",
            "Use English bond",
            "Use spirit level to assess wall tilt",
            "Estimate the number of different types of building blocks required"
        ]
    ),

    (
        "Civil Workshop - Exercise 5: Plumbing and rainwater harvesting",
        [
            "Introduction to plumbing tools",
            "Different types of pipes",
            "Types of pipe connections",
            "Traps and valves",
            "Fixtures and sanitary fittings",
            "Install a small rainwater harvesting installation in the campus"
        ]
    ),

    # PART II - MECHANICAL WORKSHOP

    (
        "Mechanical Workshop - General",
        [
            "Introduction to workshop practice",
            "Workshop safety precautions",
            "Shop floor ethics",
            "Basic first aid knowledge",
            "Study of mechanical tools and their applications",
            "Screwdrivers",
            "Spanners",
            "Allen keys",
            "Cutting pliers and accessories",
            "Bearings",
            "Seals",
            "O-rings",
            "Circlips",
            "Keys"
        ]
    ),

    (
        "Mechanical Workshop - Carpentry",
        [
            "Understanding carpentry tools",
            "T-Lap joint - model option",
            "Cross lap joint - model option",
            "Dovetail joint - model option",
            "Mortise joint - model option"
        ]
    ),

    (
        "Mechanical Workshop - Foundry",
        [
            "Understanding foundry tools",
            "Bench molding - model option",
            "Floor molding - model option",
            "Core making - model option",
            "Pattern making - model option"
        ]
    ),

    (
        "Mechanical Workshop - Sheet Metal",
        [
            "Understanding sheet metal working tools",
            "Cylindrical shape - model option",
            "Conical shape - model option",
            "Prismatic shaped job from sheet metal - model option"
        ]
    ),

    (
        "Mechanical Workshop - Fitting",
        [
            "Understanding tools used for fitting",
            "Square joint - model option",
            "V-joint - model option",
            "Male and female fitting - model option"
        ]
    ),

    (
        "Mechanical Workshop - Plumbing",
        [
            "Understanding plumbing tools",
            "Understanding pipe joints",
            "Join pipes using a minimum of three types of pipe joints"
        ]
    ),

    (
        "Mechanical Workshop - Smithy",
        [
            "Understanding tools used for smithy",
            "Demonstrate forgeability of mild steel, aluminium, alloy steel and cast steels",
            "Study forgeability in cold and hot states",
            "Observe qualitative differences in hardness",
            "Square prism - model option",
            "Hexagonal headed bolt - model option",
            "Hexagonal prism - model option",
            "Octagonal prism - model option"
        ]
    ),

    (
        "Mechanical Workshop - Welding",
        [
            "Understanding welding equipment",
            "Electric arc welding practice",
            "Make joints using electric arc welding",
            "Bead formation in horizontal position",
            "Bead formation in vertical position",
            "Bead formation in overhead position"
        ]
    ),

    (
        "Mechanical Workshop - Assembly",
        [
            "Demonstration of disassembling and assembling",
            "Cylinder and piston assembly",
            "Tail stock assembly",
            "Bicycle assembly",
            "Pump or other machine assembly"
        ]
    ),

    (
        "Mechanical Workshop - Machines",
        [
            "Demonstration and applications of shaping machine",
            "Demonstration and applications of slotting machine",
            "Demonstration and applications of milling machine",
            "Demonstration and applications of grinding machine",
            "Demonstration and applications of lathe",
            "Demonstration and applications of drilling machine"
        ]
    ),

    (
        "Mechanical Workshop - Modern manufacturing methods",
        [
            "Power tools",
            "CNC machine tools",
            "3D printing",
            "Glass cutting"
        ]
    )
]

try:
    cursor.execute("""
        SELECT curriculum_subject_id
        FROM curriculum_subjects
        WHERE subject_code = 'ESL120'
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
            "ESL120 not found in KTU 2019 CSE Semester 1 curriculum."
        )

    subject_id = subject[0]

    total_sections = 0

    for number, (topic_name, sections) in enumerate(curriculum, start=1):

        print(f"\n{number}. {topic_name}")

        cursor.execute("""
            SELECT curriculum_topic_id
            FROM curriculum_topics
            WHERE curriculum_subject_id = ?
              AND module_number = 1
              AND topic_name = ?
        """, (subject_id, topic_name))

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
            """, (subject_id, topic_name))

            topic_id = cursor.lastrowid

        for section in sections:

            cursor.execute("""
                SELECT subtopic_id
                FROM curriculum_subtopics
                WHERE curriculum_topic_id = ?
                  AND subtopic_name = ?
            """, (topic_id, section))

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
                """, (topic_id, section))

            total_sections += 1

        print("   Learning sections:", len(sections))

    connection.commit()

    print("\n========== ESL120 IMPORT SUMMARY ==========")
    print("Civil Workshop exercises:", 5)
    print("Mechanical Workshop sections:", 11)
    print("Total curriculum groups:", len(curriculum))
    print("Learning sections processed:", total_sections)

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

    print("Learning sections stored:", cursor.fetchone()[0])

    print("\nESL120 curriculum import completed successfully!")

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()