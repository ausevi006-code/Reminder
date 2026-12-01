import json
import math
import sqlite3
import threading
from datetime import date, time, timedelta
from typing import Dict, List, Optional


class DatabaseHandler:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.connection = None
        self.lock = threading.Lock()
        if not self.connect():
            raise RuntimeError(f"Could not open SQLite database: {db_path}")
        self.create_tables()

    def connect(self) -> bool:
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            return True
        except sqlite3.Error as exc:
            print(f"Error connecting to SQLite: {exc}")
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
                    mood_score INTEGER NOT NULL CHECK (mood_score BETWEEN 1 AND 5),
                    work_hours REAL NOT NULL CHECK (work_hours >= 0 AND work_hours <= 24),
                    sleep_hours REAL NOT NULL CHECK (sleep_hours >= 0 AND sleep_hours <= 24),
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
            except sqlite3.Error as exc:
                print(f"Error executing query: {exc}")
                return False

    def fetch_one(self, query: str, params: tuple = None) -> Optional[Dict]:
        with self.lock:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, params or ())
                result = cursor.fetchone()
                cursor.close()
                return dict(result) if result else None
            except sqlite3.Error as exc:
                print(f"Error fetching data: {exc}")
                return None

    def fetch_all(self, query: str, params: tuple = None) -> List[Dict]:
        with self.lock:
            try:
                cursor = self.connection.cursor()
                cursor.execute(query, params or ())
                rows = cursor.fetchall()
                cursor.close()
                return [dict(row) for row in rows]
            except sqlite3.Error as exc:
                print(f"Error fetching data: {exc}")
                return []

    def add_user(self, user_id: int, username: str = None, first_name: str = None,
                 last_name: str = None) -> bool:
        return self.execute_query("""
            INSERT INTO users (id, username, first_name, last_name, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                username=excluded.username, first_name=excluded.first_name,
                last_name=excluded.last_name, updated_at=CURRENT_TIMESTAMP
        """, (user_id, username, first_name, last_name))

    def get_user(self, user_id: int) -> Optional[Dict]:
        return self.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))

    def update_reminder_time(self, user_id: int, reminder_time: time) -> bool:
        return self.execute_query("UPDATE users SET reminder_time=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                                  (reminder_time.strftime('%H:%M:%S'), user_id))

    def update_timezone(self, user_id: int, timezone_name: str) -> bool:
        return self.execute_query("UPDATE users SET timezone=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                                  (timezone_name, user_id))

    def add_daily_entry(self, user_id: int, entry_date: date, mood_score: int,
                        work_hours: float, sleep_hours: float, comment: str = None) -> bool:
        try:
            work_hours, sleep_hours = float(work_hours), float(sleep_hours)
            if (not math.isfinite(work_hours) or not 0 <= work_hours <= 24 or
                    not math.isfinite(sleep_hours) or not 0 <= sleep_hours <= 24 or
                    isinstance(mood_score, bool) or mood_score not in range(1, 6)):
                return False
        except (TypeError, ValueError):
            return False
        return self.execute_query("""
            INSERT INTO daily_entries
                (user_id, entry_date, mood_score, work_hours, sleep_hours, comment, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, entry_date) DO UPDATE SET
                mood_score=excluded.mood_score, work_hours=excluded.work_hours,
                sleep_hours=excluded.sleep_hours, comment=excluded.comment,
                updated_at=CURRENT_TIMESTAMP
        """, (user_id, entry_date.isoformat(), mood_score, work_hours, sleep_hours, comment))

    def get_entry(self, user_id: int, entry_date: date) -> Optional[Dict]:
        return self.fetch_one("SELECT * FROM daily_entries WHERE user_id=? AND entry_date=?",
                              (user_id, entry_date.isoformat()))

    def get_entries_by_period(self, user_id: int, days: int = 7, today: date = None) -> List[Dict]:
        end = today or date.today()
        start = end - timedelta(days=days)
        return self.fetch_all("""
            SELECT * FROM daily_entries WHERE user_id=? AND entry_date BETWEEN ? AND ?
            ORDER BY entry_date DESC
        """, (user_id, start.isoformat(), end.isoformat()))

    def get_entries_by_month(self, user_id: int, today: date = None) -> List[Dict]:
        current = today or date.today()
        start = current.replace(day=1)
        return self.fetch_all("""
            SELECT * FROM daily_entries WHERE user_id=? AND entry_date >= ? AND entry_date <= ?
            ORDER BY entry_date DESC
        """, (user_id, start.isoformat(), current.isoformat()))

    def get_all_user_entries(self, user_id: int) -> List[Dict]:
        return self.fetch_all("SELECT * FROM daily_entries WHERE user_id=? ORDER BY entry_date DESC", (user_id,))

    def delete_user_entries(self, user_id: int) -> bool:
        return self.execute_query("DELETE FROM daily_entries WHERE user_id=?", (user_id,))

    def get_mood_correlation_with_sleep(self, user_id: int, days: int = 30) -> List[Dict]:
        return self.fetch_all("""
            SELECT mood_score, sleep_hours, work_hours FROM daily_entries
            WHERE user_id=? AND entry_date >= date('now', '-' || ? || ' days')
            ORDER BY entry_date DESC
        """, (user_id, days))

    def get_best_days(self, user_id: int, days: int = 30) -> List[Dict]:
        return self.fetch_all("""
            SELECT entry_date, mood_score, sleep_hours, work_hours FROM daily_entries
            WHERE user_id=? AND entry_date >= date('now', '-' || ? || ' days')
            ORDER BY mood_score DESC, entry_date DESC LIMIT 5
        """, (user_id, days))

    def save_user_state(self, user_id: int, state: str, temp_data: Dict = None) -> bool:
        try:
            encoded = json.dumps(temp_data if temp_data is not None else {})
        except (TypeError, ValueError):
            return False
        return self.execute_query("""
            INSERT INTO user_states (user_id, current_state, temp_data, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET current_state=excluded.current_state,
                temp_data=excluded.temp_data, updated_at=CURRENT_TIMESTAMP
        """, (user_id, state, encoded))

    def get_user_state(self, user_id: int) -> Optional[Dict]:
        result = self.fetch_one("SELECT * FROM user_states WHERE user_id=?", (user_id,))
        if result and result.get('temp_data'):
            try:
                result['temp_data'] = json.loads(result['temp_data'])
                if not isinstance(result['temp_data'], dict):
                    raise ValueError('state data must be an object')
            except (json.JSONDecodeError, TypeError, ValueError):
                result['temp_data'] = {}
                result['current_state'] = None
        return result

    def clear_user_state(self, user_id: int) -> bool:
        return self.execute_query("DELETE FROM user_states WHERE user_id=?", (user_id,))

    def get_all_users(self) -> List[Dict]:
        return self.fetch_all("SELECT id, username, first_name, reminder_time, timezone FROM users")

    def close(self):
        if self.connection:
            self.connection.close()
