import json
import re
import psycopg2

DB_NAME = "task1"
DB_USER = "guldanazhubandyk"
DB_PASSWORD = ""
DB_HOST = "localhost"
DB_PORT = "5432"

FILE_PATH = "task1_d.json"


def ruby_to_json(text):
    return re.sub(r':([a-zA-Z_][a-zA-Z0-9_]*)=>', r'"\1":', text)


def load_data():
    with open(FILE_PATH, "r", encoding="utf-8") as file:
        raw_text = file.read().strip()

    fixed_text = ruby_to_json(raw_text)
    data = json.loads(fixed_text)
    return data


def connect_db():
    return psycopg2.connect(
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT
    )


def create_tables(cursor):
    cursor.execute("""
        DROP TABLE IF EXISTS books_summary;
        DROP TABLE IF EXISTS books_raw;

        CREATE TABLE books_raw (
            id TEXT PRIMARY KEY,
            title TEXT,
            author TEXT,
            genre TEXT,
            publisher TEXT,
            publication_year INT,
            price TEXT
        );
    """)


def insert_books(cursor, books):
    insert_query = """
        INSERT INTO books_raw (
            id, title, author, genre, publisher, publication_year, price
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s);
    """

    for book in books:
        cursor.execute(insert_query, (
            str(book["id"]),
            book.get("title"),
            book.get("author"),
            book.get("genre"),
            book.get("publisher"),
            int(book["year"]) if book.get("year") is not None else None,
            book.get("price")
        ))


def create_summary_table(cursor):
    cursor.execute("""
        CREATE TABLE books_summary AS
        SELECT
            publication_year,
            COUNT(*) AS book_count,
            ROUND(
                AVG(
                    CASE
                        WHEN price LIKE '$%%' THEN REPLACE(price, '$', '')::numeric
                        WHEN price LIKE '€%%' THEN REPLACE(price, '€', '')::numeric * 1.2
                        ELSE NULL
                    END
                ),
                2
            ) AS average_price
        FROM books_raw
        WHERE publication_year IS NOT NULL
        GROUP BY publication_year
        ORDER BY publication_year;
    """)


def print_results(cursor):
    cursor.execute("SELECT COUNT(*) FROM books_raw;")
    raw_count = cursor.fetchone()[0]
    print(f"books_raw row count: {raw_count}")

    cursor.execute("SELECT COUNT(*) FROM books_summary;")
    summary_count = cursor.fetchone()[0]
    print(f"books_summary row count: {summary_count}")

    cursor.execute("""
        SELECT publication_year, book_count, average_price
        FROM books_summary
        ORDER BY publication_year;
    """)
    rows = cursor.fetchall()

    print("\nbooks_summary:")
    for row in rows:
        print(row)


def main():
    books = load_data()

    conn = connect_db()
    cursor = conn.cursor()

    create_tables(cursor)
    insert_books(cursor, books)
    create_summary_table(cursor)

    conn.commit()
    print_results(cursor)

    cursor.close()
    conn.close()


if __name__ == "__main__":
    main()