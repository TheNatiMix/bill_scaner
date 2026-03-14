import sqlite3
from pathlib import Path

class Database:
    def __init__(self):
        # Tworzy plik expenses.db w tym samym folderze
        db_path = Path(__file__).parent / "expenses.db"
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                name TEXT NOT NULL,
                image_path TEXT
            )
        """)
        self.conn.commit()

    def add_expense(self, amount, date, category, name, image_path=""):
        self.cursor.execute("""
            INSERT INTO expenses (amount, date, category, name, image_path)
            VALUES (?, ?, ?, ?, ?)
        """, (amount, date, category, name, image_path))
        self.conn.commit()

    def get_all_expenses(self):
        self.cursor.execute("SELECT amount, date, category, name FROM expenses")
        return self.cursor.fetchall()

    def close(self):
        self.conn.close()