import random


CUSTOM_TOPIC_REVIEW_AREAS = {
    ("computer networks", "application layer"): [
        "HTTP and HTTPS",
        "Domain Name System (DNS)",
        "Simple Mail Transfer Protocol (SMTP)",
    ],
    ("computer networks", "transport layer"): [
        "Transmission Control Protocol (TCP)",
        "User Datagram Protocol (UDP)",
        "Port numbers and process multiplexing",
    ],
    ("computer networks", "network layer"): [
        "IP addressing",
        "Packet forwarding",
        "Routing between networks",
    ],
    ("computer networks", "data link layer"): [
        "Framing",
        "Media access control (MAC) addresses",
        "Error detection on a link",
    ],
    ("computer networks", "physical layer"): [
        "Transmission media",
        "Signal encoding",
        "Bit transmission and data rate",
    ],
    ("database management system", "normalization"): [
        "First, second, and third normal forms",
        "Functional dependencies",
        "Reducing insertion, update, and deletion anomalies",
    ],
    ("database management system", "transactions"): [
        "Atomicity, consistency, isolation, and durability (ACID)",
        "Commit and rollback",
        "Serializability and concurrent execution",
    ],
    ("database management system", "indexing"): [
        "B-tree indexes",
        "Hash indexes",
        "Using indexes to speed up data retrieval",
    ],
    ("database management system", "sql queries"): [
        "SELECT and WHERE clauses",
        "JOIN operations",
        "GROUP BY and aggregate functions",
    ],
    ("database management system", "relational algebra"): [
        "Selection and projection",
        "Set operations on relations",
        "Join operations",
    ],
}

QUESTION_STEMS = (
    'According to the syllabus outline for "{topic}", which item is included?',
    'Which learning area belongs to "{topic}"?',
    'When reviewing "{topic}", which concept should be included?',
)


def _curriculum_review_areas(cursor, curriculum_topic_id):
    cursor.execute("""
        SELECT ct.topic_name, ct.curriculum_subject_id
        FROM curriculum_topics ct
        WHERE ct.curriculum_topic_id = ?
    """, (curriculum_topic_id,))
    topic = cursor.fetchone()
    if topic is None:
        raise ValueError(
            f"Curriculum topic {curriculum_topic_id} does not exist."
        )

    topic_name, curriculum_subject_id = topic
    cursor.execute("""
        SELECT subtopic_name
        FROM curriculum_subtopics
        WHERE curriculum_topic_id = ?
        ORDER BY subtopic_id
    """, (curriculum_topic_id,))
    correct_areas = [row[0] for row in cursor.fetchall()]
    if not correct_areas:
        raise ValueError(
            f"No syllabus review areas are available for {topic_name}."
        )

    cursor.execute("""
        SELECT DISTINCT other_subtopic.subtopic_name
        FROM curriculum_subtopics other_subtopic
        JOIN curriculum_topics other_topic
          ON other_topic.curriculum_topic_id =
             other_subtopic.curriculum_topic_id
        WHERE other_topic.curriculum_subject_id = ?
          AND other_topic.curriculum_topic_id != ?
        ORDER BY other_subtopic.subtopic_name
    """, (curriculum_subject_id, curriculum_topic_id))
    distractors = [
        row[0] for row in cursor.fetchall()
        if row[0].casefold() not in {
            area.casefold() for area in correct_areas
        }
    ]

    return topic_name, correct_areas, distractors


def _custom_review_areas(topic_name, subject_name):
    key = ((subject_name or "").strip().casefold(), topic_name.strip().casefold())
    return topic_name, CUSTOM_TOPIC_REVIEW_AREAS.get(key, [])


def _build_review_questions(topic_name, correct_areas, distractors, seed):
    if not correct_areas:
        raise ValueError(
            f"No syllabus review areas are available for {topic_name}."
        )
    if len(set(distractors)) < 3:
        raise ValueError(
            f"At least three topic-specific distractors are needed for "
            f"{topic_name}."
        )

    questions = []
    for index, stem in enumerate(QUESTION_STEMS):
        answer = correct_areas[index % len(correct_areas)]
        rng = random.Random(f"{seed}:{index}")
        options = [answer] + rng.sample(
            sorted(set(distractors) - {answer}),
            3
        )
        rng.shuffle(options)
        correct_option = "ABCD"[options.index(answer)]
        questions.append((
            stem.format(topic=topic_name),
            options,
            correct_option,
            f"{answer} is included in the review outline for {topic_name}.",
        ))

    return questions


def seed_quiz_questions_for_topic(
    connection,
    topic_id,
    curriculum_topic_id=None,
    topic_name=None,
    subject_name=None,
):
    cursor = connection.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM quiz_questions WHERE topic_id = ?",
        (topic_id,)
    )
    existing_count = cursor.fetchone()[0]
    required_count = max(0, 3 - existing_count)
    if required_count == 0:
        return 0

    if curriculum_topic_id is not None:
        topic_name, correct_areas, distractors = _curriculum_review_areas(
            cursor,
            curriculum_topic_id
        )
        seed = curriculum_topic_id
    else:
        topic_name, correct_areas = _custom_review_areas(
            topic_name or "",
            subject_name
        )
        distractors = [
            area
            for (subject, other_topic), areas in CUSTOM_TOPIC_REVIEW_AREAS.items()
            if subject == (subject_name or "").strip().casefold()
            and other_topic != topic_name.casefold()
            for area in areas
        ]
        seed = f"{subject_name}:{topic_name}"

    questions = _build_review_questions(
        topic_name,
        correct_areas,
        distractors,
        seed
    )

    for question_text, options, correct_option, explanation in questions[:required_count]:
        cursor.execute("""
            INSERT INTO quiz_questions (
                topic_id,
                question_text,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_option,
                explanation
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            topic_id,
            question_text,
            options[0],
            options[1],
            options[2],
            options[3],
            correct_option,
            explanation
        ))

    return min(required_count, len(questions))
