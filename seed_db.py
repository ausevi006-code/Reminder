"""
 test data for 5 Ingush users
Run this script AFTER running bot.py at least once to create the DB structure.
"""

import sqlite3
import random
from datetime import datetime, timedelta
import config

# List of Ingush names
users_data = [
    (7454529737, 'AushevIG', 'Ibragim', 'Aushev'),     
    (1111111111, 'Kostoev_A', 'Adam', 'Kostoev'),
    (2222222222, 'Oziev_M', 'Magomed', 'Oziev'),
    (3333333333, 'Yandiev_R', 'Ruslan', 'Yandiev'),
    (4444444444, 'Gazgireev_T', 'Timur', 'Gazgireev')
]

def seed_database():
    print("Connecting to database...")
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    try:
        print("Inserting users...")
        for user_id, username, first_name, last_name in users_data:
            cursor.execute("""
                INSERT OR REPLACE INTO users (id, username, first_name, last_name, reminder_time, timezone)
                VALUES (?, ?, ?, ?, '20:00:00', 'Europe/Moscow')
            """, (user_id, username, first_name, last_name))
        
        print("Generating daily entries for the last 14 days...")
        today = datetime.now().date()
        
        for user_id, _, _, _ in users_data:
            for i in range(14):
                day_date = today - timedelta(days=i)
                
                mood = random.randint(2, 5) 
                
                sleep_hours = round(random.uniform(6.0, 9.0), 1)
                
                if day_date.weekday() >= 5: 
                    work_hours = round(random.uniform(1.0, 4.0), 1)
                else:
                    work_hours = round(random.uniform(4.0, 10.0), 1)
                
                if sleep_hours < 6.5:
                    mood = min(mood, 3) 
                
                comment = ""
                if mood == 5:
                    comment = "Отличный день!"
                elif mood == 2:
                    comment = "Тяжелый день..."
                
                cursor.execute("""
                    INSERT OR IGNORE INTO daily_entries 
                    (user_id, entry_date, mood_score, work_hours, sleep_hours, comment)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (user_id, day_date.isoformat(), mood, work_hours, sleep_hours, comment))
        
        conn.commit()
        print(f"✅ Successfully seeded data for {len(users_data)} users!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        conn.rollback()
    finally:
        conn.close()
        print("Database connection closed.")

if __name__ == '__main__':
    seed_database()