import sqlite3
import json
import math
import threading
from datetime import datetime, date, time
from typing import Optional, List, Dict


class DatabaseHandler:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.connection = None
        self.lock = threading.Lock()
        self.connect()
        self.create_tables()

    def connect(self) -> bool:
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            return True
        except Exception as e:
            print(f"Error connecting to SQLite: {e}")
            return False

    def create_tables(self):
        with self.lock:
            cursor = self.connection.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, last_name TEXT,
                reminder_time TEXT DEFAULT '20:00:00', timezone TEXT DEFAULT 'UTC',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                entry_date DATE NOT NULL,
                mood_score INTEGER NOT NULL CHECK (mood_score >= 1 AND mood_score <= 5),
                work_hours REAL NOT NULL CHECK (work_hours >= 0 AND work_hours <= 24),
                sleep_hours REAL NOT NOT NULL CHECK (sleep_hours >= 0 AND sleep_hours <= 24),
                comment TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                UNIQUE (user_id, entry_date)
            )
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_states (
                user_id INTEGER PRIMARY KEY,
                current_state TEXT,
                temp_data TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_entries_user_id ON daily_entries(user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_entries_date ON daily_entries(entry_date)")
            self.connection.commit()
            cursor.close()

    def execute_query(self, query: str, params: tuple = None) -> bool:
        with self.lock:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, params or ())
                self.connection.commit()
                cursor.close()
                return True
            except Exception as e:
                print(f"Error executing query: {e}")
                return False

    def fetch_one(self, query: str, params: tuple = None) -> Optional[Dict]:
        with self.lock:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, params or ())
                result = cursor.fetchone()
                cursor.close()
                return dict(result) if result else None
            except Exception as e:
                print(f"Error fetching data: {e}")
                return None

    def fetch_all(self, query: str, params: tuple = None) -> List[Dict]:
        with self.lock:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, params or ())
                results = cursor.fetchall()
                cursor.close()
                return [dict(row) for row in results]
            except Exception as e:
                print(f"Error fetching data: {e}")
                return []

    def add_user(self, user_id: int, username: str = None,
                 first_name: str = None, last_name: str = None) -> bool:
        query = """
        INSERT INTO users (id, username, first_name, last_name, updated_at)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            username = excluded.username,
            first_name = excluded.first_name,
            last_name = excluded.last_name,
            updated_at = CURRENT_TIMESTAMP
        """
        return self.execute_query(query, (user_id, username, first_name, last_name))

    def get_user(self, user_id: int) -> Optional[Dict]:
        return self.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))

    def update_reminder_time(self, user_id: int, reminder_time: time) -> bool:
        query = "UPDATE users SET reminder_time = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?"
        return self.execute_query(query, (reminder_time.strftime('%H:%M:%S'), user_id))

    def add_daily_entry(self, user_id: int, entry_date: date, mood_score: int,
                        work_hours: float, sleep_hours: float, comment: str = None) -> bool:
        if not math.isfinite(work_hours) or not 0 <= work_hours <= 24:
            return False
        if not math.isfinite(sleep_hours) or not 0 <= sleep_hours <= 24:
            return False
        if mood_score not in range(1, 6):
            return False
        query = """
        INSERT INTO daily_entries
        (user_id, entry_date, mood_score, work_hours, sleep_hours, comment, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id, entry_date) DO UPDATE SET
            mood_score = excluded.mood_score,
            work_hours = excluded.work_hours,
            sleep_hours = excluded.sleep_hours,
            comment = excluded.comment,
            updated_at = CURRENT_TIMESTAMP
        """
        return self.execute_query(query, (user_id, entry_date.isoformat(), mood_score,
                                         work_hours, sleep_hours, comment))

    def get_entry(self, user_id: int, entry_date: date) -> Optional[Dict]:
        return self.fetch_one("SELECT * FROM daily_entries WHERE user_id = ? AND entry_date = ?",
                              (user_id, entry_date.isoformat()))

    def get_entries_by_period(self, user_id: int, days: int = 7) -> List[Dict]:
        query = """
        SELECT * FROM daily_entries
        WHERE user_id = ? AND entry_date >= date('now', '-' || ? || ' days')
        ORDER BY entry_date DESC
        """
        return self.fetch_all(query, (user_id, days))

    def get_entries_by_month(self, user_id: int) -> List[Dict]:
        query = """
        SELECT * FROM daily_entries
        WHERE user_id = ? AND strftime('%Y-%m', entry_date) = strftime('%Y-%m', 'now')
        ORDER BY entry_date DESC
        """
        return self.fetch_all(query, (user_id,))

    def get_all_user_entries(self, user_id: int) -> List[Dict]:
        return self.fetch_all("SELECT * FROM daily_entries WHERE user_id = ? ORDER BY entry_date DESC", (user_id,))

    def delete_user_entries(self, user_id: int) -> bool:
        return self.execute_query("DELETE FROM daily_entries WHERE user_id = ?", (user_id,))

    def get_mood_correlation_with_sleep(self, user_id: int, days: int = 30) -> List[Dict]:
        query = """
        SELECT mood_score, sleep_hours, work_hours FROM daily_entries
        WHERE user_id = ? AND entry_date >= date('now', '-' || ? || ' days')
        ORDER BY entry_date DESC
        """
        return self.fetch_all(query, (user_id, days))

    def get_best_days(self, user_id: int, days: int = 30) -> List[Dict]:
        query = """
        SELECT entry_date, mood_score, sleep_hours, work_hours FROM daily_entries
        WHERE user_id = ? AND entry_date >= date('now', '-' || ? || ' days')
        ORDER BY mood_score DESC, entry_date DESC LIMIT 5
        """
        return self.fetch_all(query, (user_id, days))

    def save_user_state(self, user_id: int, state: str, temp_data: Dict = None) -> bool:
        query = """
        INSERT INTO user_states (user_id, current_state, temp_data, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
            current_state = excluded.current_state,
            temp_data = excluded.temp_data,
            updated_at = CURRENT_TIMESTAMP
        """
        temp_data_json = json.dumps(temp_data) if temp_data is not None else None
        return self.execute_query(query, (user_id, state, temp_data_json))

    def get_user_state(self, user_id: int) -> Optional[Dict]:
        result = self.fetch_one("SELECT * FROM user_states WHERE user_id = ?", (user_id,))
        if result and result.get('temp_data'):
            try:
                result['temp_data'] = json.loads(result['temp_data'])
            except (json.JSONDecodeError, TypeError):
                result['temp_data'] = {}
                result['current_state'] = None
        return result

    def clear_user_state(self, user_id: int) -> bool:
        return self.execute_query("DELETE FROM user_states WHERE user_id = ?", (user_id,))

    def get_all_users(self) -> List[Dict]:
        return self.fetch_all("SELECT id, username, first_name, reminder_time, timezone FROM users")

    def close(self):
        if self.connection:
            self.connection.close()
