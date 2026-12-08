from database.db import get_connection

connection = get_connection()
cursor = connection.cursor()


def add_column_if_missing(table, column, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    existing_columns = [row[1] for row in cursor.fetchall()]

    if column not in existing_columns:
        cursor.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {definition}"
        )
        print(f"Added column: {table}.{column}")
    else:
        print(f"Already exists: {table}.{column}")


try:
    print("\nStarting curriculum reference migration...\n")

    # Connect student-specific subjects to central curriculum subjects.
    add_column_if_missing(
        "subjects",
        "curriculum_subject_id",
        "INTEGER REFERENCES curriculum_subjects(curriculum_subject_id)"
    )

    # Connect student-specific topics to central curriculum topics.
    add_column_if_missing(
        "topics",
        "curriculum_topic_id",
        "INTEGER REFERENCES curriculum_topics(curriculum_topic_id)"
    )

    # Add indexes for faster curriculum lookups.
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_subjects_curriculum_subject
        ON subjects(curriculum_subject_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS
        idx_topics_curriculum_topic
        ON topics(curriculum_topic_id)
    """)

    connection.commit()

    print("\nMigration completed successfully!")

    print("\nUpdated table structures:")

    for table in ["subjects", "topics"]:
        print(f"\n{table.upper()}")

        cursor.execute(f"PRAGMA table_info({table})")

        for column in cursor.fetchall():
            print(column[1], "-", column[2])

except Exception as error:
    connection.rollback()
    print("\nMigration failed:", error)

finally:
    connection.close()