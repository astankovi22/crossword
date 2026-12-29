"""
Convert words.csv into a SQLite database (words.db).

This is a one-time (or run-whenever-the-csv-changes) conversion step.
Afterwards, the crossword generator can read words straight from the
database instead of re-reading and re-parsing the csv file every time.

Table layout, kept intentionally simple:

    words
    -----
    word        TEXT     the word itself, stored in uppercase
    length      INTEGER  how many letters the word has
    definition  TEXT     the clue / definition text

An index on "length" is added because the crossword generator's most
common question is going to be "give me all words of length 7" - the
index makes that lookup fast even as the word list grows.
"""

import csv
import sqlite3

CSV_PATH = "words.csv"
DATABASE_PATH = "words.db"


def create_table(database_connection):
    """Create the words table (and its index) if they don't exist yet."""
    database_connection.execute(
        """
        CREATE TABLE IF NOT EXISTS words (
            word TEXT NOT NULL,
            length INTEGER NOT NULL,
            definition TEXT
        )
        """
    )
    database_connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_words_length ON words(length)"
    )


def load_csv_rows(csv_path, encoding="utf-8"):
    """Read word,length,definition rows out of the csv file and return
    them as a list of (word, length, definition) tuples, ready to insert."""
    rows_to_insert = []

    with open(csv_path, newline="", encoding=encoding) as csv_file:
        csv_reader = csv.reader(csv_file)
        for row in csv_reader:
            if len(row) < 3:
                continue  # skip any blank or malformed lines

            word = row[0].strip().upper()
            definition = row[2].strip()
            word_length = len(word)  # trust the word itself, not the csv number

            rows_to_insert.append((word, word_length, definition))

    return rows_to_insert


def fill_table_from_csv(database_connection, csv_path):
    """Empty the words table, then insert every row from the csv file."""
    database_connection.execute("DELETE FROM words")

    rows_to_insert = load_csv_rows(csv_path)
    database_connection.executemany(
        "INSERT INTO words (word, length, definition) VALUES (?, ?, ?)",
        rows_to_insert,
    )
    database_connection.commit()

    return len(rows_to_insert)


if __name__ == "__main__":
    connection = sqlite3.connect(DATABASE_PATH)

    create_table(connection)
    number_of_words_inserted = fill_table_from_csv(connection, CSV_PATH)

    print(f"Inserted {number_of_words_inserted} words into {DATABASE_PATH}")

    connection.close()